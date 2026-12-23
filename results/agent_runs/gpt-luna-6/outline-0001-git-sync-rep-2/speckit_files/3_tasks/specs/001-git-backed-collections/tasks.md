---
description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/git-sync-api.yaml`, and `quickstart.md`

**Tests**: The specification does not explicitly request test tasks. Independent test criteria are listed for each story; implementation should follow the existing focused Vitest and quickstart practices described in the design documents.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an incremental feature.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits separate files and has no incomplete prerequisite.
- **[Story]**: User story this task belongs to (US1–US5).
- Each task names the implementation file paths.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add shared Git synchronization types used by the feature layers.

- [ ] T001 [P] Define Git provider, direction, link status, run trigger, run direction, and run status types in `shared/types/gitSync.ts` and export them from `shared/types/index.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist link and run state and establish safe repository transport before story work begins.

- [ ] T002 Create the migration for `GitLink`, `GitFileLink`, `GitSyncRun`, and the workspace `gitSyncEnabled` setting in `server/migrations/`.
- [ ] T003 Implement the `GitLink` model, associations, encrypted fields, active-link uniqueness, and indexes in `server/models/GitLink.ts`; use `specs/001-git-backed-collections/data-model.md` as the canonical definition for `GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.encryptedCredentials`, `GitLink.branch`, `GitLink.folderPath`, `GitLink.direction`, `GitLink.encryptedWebhookSecret`, `GitLink.status`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.unlinkedAt`, `GitLink.createdAt`, and `GitLink.updatedAt`.
- [ ] T004 [P] Implement the `GitFileLink` and `GitSyncRun` models, associations, uniqueness, and indexes in `server/models/GitFileLink.ts` and `server/models/GitSyncRun.ts`; use `specs/001-git-backed-collections/data-model.md` as the canonical definition for `GitFileLink.id`, `GitFileLink.gitLinkId`, `GitFileLink.documentId`, `GitFileLink.repositoryPath`, `GitFileLink.lastSyncedBlobId`, `GitFileLink.lastSyncedCommit`, `GitFileLink.conflictPath`, `GitFileLink.conflictedAt`, `GitFileLink.createdAt`, `GitFileLink.updatedAt`, `GitSyncRun.id`, `GitSyncRun.gitLinkId`, `GitSyncRun.trigger`, `GitSyncRun.direction`, `GitSyncRun.status`, `GitSyncRun.sourceCommit`, `GitSyncRun.changedFileCount`, `GitSyncRun.createdDocumentCount`, `GitSyncRun.updatedDocumentCount`, `GitSyncRun.archivedDocumentCount`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.diagnostic`, `GitSyncRun.createdAt`, and `GitSyncRun.updatedAt`.
- [ ] T005 [P] Implement the shell-free HTTPS Git Smart HTTP client and bounded fetch, ref, tree, blob, commit, and push operations in `server/utils/GitRepositoryClient.ts`.
- [ ] T006 [P] Implement repository URL parsing, credential extraction, HTTPS destination and redirect validation, and per-run pinned egress proxy support in `server/utils/GitRepositoryUrl.ts` and `server/utils/GitRepositoryEgressProxy.ts`.
- [ ] T007 Register Git link, file mapping, and sync run associations and export the models from `server/models/index.ts`.

**Checkpoint**: Persistence and the repository transport boundary are available to all user stories.

---

## Phase 3: User Story 1 — Link a collection to Git (Priority: P1, MVP)

**Goal**: A collection manager can validate a Git repository, save a link, receive webhook setup information, and start the initial import.

**Independent Test**: A collection manager tests a valid repository, saves its branch/folder/direction, receives manager-only webhook setup details, and sees the initial import create correctly nested Markdown documents; invalid credentials or a missing branch produce safe operation and provider diagnostics without saving a connected link.

### Implementation

- [ ] T008 [P] [US1] Implement provider detection and provider-neutral repository access diagnostics in `server/utils/GitProvider.ts`.
- [ ] T009 [US1] Add Git link request and response validation schemas for test, create, info, update, takeover, runs, and unlink operations in `server/routes/api/gitLinks/schema.ts`, matching `specs/001-git-backed-collections/contracts/git-sync-api.yaml`.
- [ ] T010 [US1] Implement the connection-test command to verify repository access, branch, folder, and permissions and return scrubbed operation diagnostics in `server/commands/gitLinksTest.ts`.
- [ ] T011 [US1] Implement manager-authorized `gitLinks.test` RPC handling in `server/routes/api/gitLinks/gitLinks.ts` and register it in `server/routes/api/gitLinks/index.ts`.
- [ ] T012 [US1] Implement link creation and the manager-authorized `gitLinks.create` RPC response, including encrypted credential/webhook-secret persistence, initial `GitSyncRun` creation, manager-only webhook setup details, and after-commit initial-import scheduling in `server/commands/GitLinkCreateCommand.ts` and `server/routes/api/gitLinks/gitLinks.ts`.
- [ ] T013 [US1] Implement Outline Markdown front matter and repository path conversion, including `title`, `index.md` parent mapping, and nested folder placement, in `server/converters/GitMarkdownConverter.ts`.
- [ ] T014 [US1] Implement the initial import worker to fetch the selected branch and folder at a pinned commit, create linked documents and file mappings, record run progress/outcome, and update the successful link cursor in `server/queues/tasks/GitSyncTask.ts`.
- [ ] T015 [US1] Implement secret-safe link and run presenters, with webhook signing details available only to link managers, in `server/presenters/GitLinkPresenter.ts` and `server/presenters/GitSyncRunPresenter.ts`.
- [ ] T016 [P] [US1] Implement the client Git link model and coalesced link/status fetch and mutation actions in `app/models/GitLink.ts` and `app/stores/GitLinkStore.ts`.
- [ ] T017 [US1] Implement the collection manager setup flow for repository URL/credentials, branch, folder, sync direction, connection testing, save, webhook setup, and initial-run progress in `app/scenes/Collection/components/GitLinkSetup.tsx`.

**Checkpoint**: A manager can create and initially import a valid repository link without exposing secrets in reader status.

---

## Phase 4: User Story 2 — Keep Outline documents current from Git (Priority: P1)

**Goal**: Verified notifications trigger ordered reconciliation of Git changes, preserving document identity, history, permissions, and active collaboration.

**Independent Test**: Push added, changed, moved, and removed Markdown files to the linked branch, repeat/out-of-order notifications, and push to another branch; confirm only selected-branch state is applied, valid `outline_id` moves retain the document, removals archive it, Git authorship and images are handled, and open documents update live.

### Implementation

- [ ] T018 [P] [US2] Implement raw-body signature and token validation adapters for GitHub, GitLab, and Gitea notifications in `server/utils/gitProviders/GitHubWebhook.ts`, `server/utils/gitProviders/GitLabWebhook.ts`, and `server/utils/gitProviders/GiteaWebhook.ts`.
- [ ] T019 [US2] Implement the public Git notification endpoint to validate provider messages, accept generic notifications only as bounded signals, deduplicate them, and enqueue reconciliation in `server/routes/webhooks/gitLinks.ts` and register it in `server/routes/index.ts`.
- [ ] T020 [US2] Extend the Git sync worker to serialize work per link, re-fetch canonical selected-branch state, ignore stale commits and other branches, and reconcile incoming notifications in `server/queues/tasks/GitSyncTask.ts`.
- [ ] T021 [US2] Implement tree diff handling for added, changed, renamed, and removed tracked Markdown files, archiving removed documents and updating file checkpoints transactionally in `server/commands/GitInboundSyncCommand.ts`.
- [ ] T022 [US2] Resolve `outline_id` only within the linked team and collection, update/move matching documents in place, and create new documents for missing or invalid references in `server/commands/GitInboundSyncCommand.ts`.
- [ ] T023 [US2] Resolve relative images from the same fetched commit and copy absolute image URLs into Outline attachments while recording per-file missing-image diagnostics in `server/converters/GitMarkdownConverter.ts` and `server/commands/GitInboundSyncCommand.ts`.
- [ ] T024 [US2] Map commit author email to a workspace member or fall back to the link owner while retaining Git author source metadata in `server/commands/GitInboundSyncCommand.ts`.
- [ ] T025 [US2] Apply imported document content through the existing collaborative document update path and preserve normal revision, activity, and after-commit notifications in `server/commands/GitInboundSyncCommand.ts`.
- [ ] T026 [US2] Enforce Git-only document content, title, publish, move, and delete restrictions in `server/policies/document.ts` and expose read-only editor affordances in `app/scenes/Document/components/Document.tsx`.

**Checkpoint**: Valid selected-branch changes reconcile in order, while unrelated branches and untrusted webhook contents cannot alter collection documents.

---

## Phase 5: User Story 3 — Send Outline edits back to Git (Priority: P1)

**Goal**: Changes in two-way links are written to the corresponding repository files with stable document references, editor attribution, and safe conflict handling.

**Independent Test**: Edit, publish, create, and move documents in a two-way collection; confirm debounced commits land at matching paths with `outline_id` and editor attribution. Change a remote file before an outbound write and confirm the Git version remains intact, the Outline version becomes a conflict copy, and the document shows a conflict notice.

### Implementation

- [ ] T027 [US3] Schedule optional outbound synchronization after successful document and collection changes, excluding Git-originated updates and Git-only links, in `server/commands/DocumentMutationsCommand.ts` and `server/commands/CollectionDocumentsMoveCommand.ts`.
- [ ] T028 [P] [US3] Implement Markdown serialization with title front matter, validated `outline_id`, repository folder paths, and document move/delete mapping in `server/converters/GitMarkdownConverter.ts`.
- [ ] T029 [US3] Implement link/document-scoped delayed queue jobs that coalesce edits for up to 60 seconds, read the latest document state, and serialize work per link in `server/queues/tasks/GitSyncTask.ts`.
- [ ] T030 [US3] Implement compare-before-write against each file mapping checkpoint, retry fetch on non-fast-forward rejection, preserve changed remote blobs, and create uniquely named conflict copies with conflict metadata in `server/commands/GitOutboundSyncCommand.ts`.
- [ ] T031 [US3] Commit outbound Markdown using the Outline editor’s name/email as Git author and Outline as committer in `server/commands/GitOutboundSyncCommand.ts`.
- [ ] T032 [US3] Display the conflict state and link to its conflict copy on the linked document in `app/scenes/Document/components/Document.tsx` and `app/scenes/Collection/components/GitConflictNotice.tsx`.

**Checkpoint**: Two-way document mutations reach Git within the configured debounce and overlapping edits preserve both versions.

---

## Phase 6: User Story 4 — Understand sync status and resolve problems (Priority: P2)

**Goal**: Collection readers and managers can inspect repository identity, recent runs, safe diagnostics, and current sync state in private and public collection views.

**Independent Test**: As a collection reader and public-share visitor, view the linked repository, branch, last successful commit/time, recent runs, webhook address, and latest diagnostic; confirm secrets are absent and a failed run explains its attempted operation and provider response.

### Implementation

- [ ] T033 [US4] Implement reader-safe status and bounded recent-run RPC presenters for `gitLinks.info` and `gitLinks.runs` in `server/routes/api/gitLinks/gitLinks.ts` and `server/presenters/GitLinkPresenter.ts`.
- [ ] T034 [P] [US4] Add secret-free Git synchronization metadata to the public collection presenter in `server/presenters/CollectionPresenter.ts`.
- [ ] T035 [P] [US4] Extend the client Git link model/store to load reader status, recent runs, diagnostics, and public collection metadata in `app/models/GitLink.ts`, `app/stores/GitLinkStore.ts`, and `app/models/Collection.ts`.
- [ ] T036 [US4] Add the “Synced with Git” badge, repository/branch/commit summary, and “Open in Git” link to `app/scenes/Collection/components/GitSyncBadge.tsx` and `app/scenes/Collection/components/Header.tsx`.
- [ ] T037 [US4] Implement the sync history panel with run progress, webhook address, safe error details, and manager-only webhook secret setup in `app/scenes/Collection/components/GitSyncPanel.tsx`.
- [ ] T038 [US4] Render the secret-free Git status badge and repository link on public collection shares in `app/scenes/Shared/Collection.tsx`.

**Checkpoint**: Readers can diagnose sync state from collection views without seeing repository credentials or webhook secrets.

---

## Phase 7: User Story 5 — Manage a link through team changes (Priority: P2)

**Goal**: Workspace administrators control feature availability, and collection managers can update, take over, pause/resume, and unlink a connection while retaining documents and existing access rules.

**Independent Test**: Disable and re-enable workspace Git sync, update link settings, transfer ownership from an inactive owner, deny a non-manager mutation, and unlink; confirm work pauses/resumes, documents and collection permissions remain, and no work runs after unlink.

### Implementation

- [ ] T039 [US5] Add the default-enabled workspace Git sync setting and administrator-only update validation in `server/models/Team.ts` and `server/routes/api/teams/schema.ts`; use `specs/001-git-backed-collections/data-model.md` as the canonical definition for `Workspace setting.gitSyncEnabled`.
- [ ] T040 [US5] Implement manager-authorized link update, ownership takeover, and unlink commands; clear encrypted secrets on unlink while retaining run history and collection documents in `server/commands/GitLinkUpdateCommand.ts`, `server/commands/GitLinkTakeOwnershipCommand.ts`, and `server/commands/GitLinkUnlinkCommand.ts`.
- [ ] T041 [US5] Expose `gitLinks.update`, `gitLinks.takeOwnership`, and `gitLinks.unlink` RPC actions and administrator-only workspace setting updates in `server/routes/api/gitLinks/gitLinks.ts` and `server/routes/api/teams/teams.ts`.
- [ ] T042 [US5] Recheck workspace setting and active link state before scheduling and applying jobs; pause queued inbound/outbound work and enqueue current-branch reconciliation when re-enabled in `server/queues/tasks/GitSyncTask.ts` and `server/commands/GitLinkLifecycleCommand.ts`.
- [ ] T043 [US5] Add manager controls for editing branch/folder/direction/credentials, taking ownership, unlinking, and administrator workspace enablement in `app/scenes/Collection/components/GitLinkSettings.tsx` and `app/scenes/Settings/GitSync.tsx`.
- [ ] T044 [US5] Preserve link operation when the owner leaves or is suspended, and enforce collection-management authorization for all link mutations in `server/policies/gitLink.ts` and `server/commands/GitLinkLifecycleCommand.ts`.

**Checkpoint**: Workspace and collection managers can control link lifecycle without changing collection/document access or deleting linked content.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close security, retention, and operational gaps across all stories.

- [ ] T045 [P] Scrub repository userinfo, authorization values, signing secrets, and token-like content from logs, errors, and persisted diagnostics in `server/utils/GitRepositoryClient.ts`, `server/utils/GitRepositoryUrl.ts`, and `server/presenters/GitSyncRunPresenter.ts`.
- [ ] T046 [P] Add bounded Git repository operation timeouts, output/file-count/repository-size limits, noninteractive execution settings, and temporary credential/worktree cleanup in `server/utils/GitRepositoryClient.ts`.
- [ ] T047 [P] Implement bounded terminal sync-run history cleanup without changing the last successful link cursor in `server/queues/tasks/CleanupOldGitSyncRunsTask.ts` and register it in `server/queues/tasks/index.ts` and `server/queues/index.ts`.
- [ ] T048 Review contract coverage across `server/routes/api/gitLinks/schema.ts`, `server/routes/api/gitLinks/gitLinks.ts`, and `server/routes/webhooks/gitLinks.ts`; align request/response shapes and status codes with `specs/001-git-backed-collections/contracts/git-sync-api.yaml`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared types can be added immediately.
- **Foundational (Phase 2)**: Depends on shared types and blocks all user stories because models, migrations, and repository transport are common prerequisites.
- **User Stories (Phases 3–7)**: Depend on the foundation. US2 and US3 both build on US1 link and initial import behavior; US4 presents status produced by US1–US3; US5 controls lifecycle and scheduling across all stories.
- **Polish (Phase 8)**: Depends on the desired stories being implemented; security scrubbing and operation bounds can be developed alongside their named modules once those modules exist.

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2. Delivers the MVP link, test, and initial import.
- **US2 (P1)**: Requires US1 link configuration, file mappings, and initial reconciliation worker.
- **US3 (P1)**: Requires US1 mappings and Git client; consumes the inbound checkpoints and conflict metadata used by US2.
- **US4 (P2)**: Depends on run and link status created by US1–US3; its reader-safe presenters may begin after US1.
- **US5 (P2)**: Depends on link records and queue lifecycle from US1–US3; administrator control can proceed after the foundational workspace setting migration.

### Parallel Opportunities

- T004, T005, and T006 can proceed alongside T003 after T002; T008 and T016 can proceed independently within US1 after Phase 2.
- In US2, T018 can proceed independently from T021–T025; T026 is isolated to policy and editor affordances.
- In US3, T028 can proceed independently from the event scheduling task T027; conflict presentation T032 is separate from the outbound command work.
- In US4, T034 and T035 can proceed in parallel; badge and public share components can be implemented in separate files after client status shapes are available.
- In US5, the settings UI T043 can proceed separately from lifecycle commands once the RPC contract is agreed.
- Polish tasks T045–T047 touch separate concerns and can proceed in parallel after their target modules exist.

## Parallel Example: User Story 1

```text
After Phase 2:
Task T008: Add provider detection and normalized diagnostics in server/utils/GitProvider.ts
Task T016: Add client model and store in app/models/GitLink.ts and app/stores/GitLinkStore.ts

After request schemas are agreed:
Task T010: Implement the repository connection-test command
Task T017: Build the collection manager setup UI against the Git link client model
```

## Parallel Example: User Story 2

```text
After US1 link and initial import are available:
Task T018: Add provider webhook signature adapters
Task T026: Enforce Git-only write restrictions and read-only editor affordances
Task T023: Add commit-pinned image resolution to the Markdown conversion path
```

## Parallel Example: User Story 3

```text
After US1 mapping/checkpoint models exist:
Task T028: Implement Git Markdown serialization and outline_id metadata
Task T032: Implement the document conflict notice component
```

## Parallel Example: User Story 4

```text
Once status presenters are defined:
Task T034: Add public collection status metadata
Task T035: Add client status and recent-run state
```

## Parallel Example: User Story 5

```text
Once lifecycle RPC shapes are agreed:
Task T043: Build manager and administrator settings controls
Task T044: Implement owner-independent link authorization and lifecycle behavior
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to test repository access, save a link, and import nested Markdown.
3. Validate US1 independently using the connection and import scenarios in `specs/001-git-backed-collections/quickstart.md`.
4. Continue to inbound and outbound synchronization after the link and initial-import foundation is reviewable.

### Incremental Delivery

1. Deliver US1 for manager setup and initial import.
2. Add US2 for verified inbound Git synchronization and Git-only read behavior.
3. Add US3 for outbound edits and conflict preservation.
4. Add US4 for reader-visible status and diagnostics.
5. Add US5 for workspace controls, ownership, and unlink lifecycle.

### Suggested MVP Scope

US1 is the MVP: connection testing, manager-authorized link creation, webhook setup details, and initial import of nested Markdown into the selected collection.

## Notes

- `[P]` marks tasks that touch separate files and have no dependency on an incomplete task.
- User-story labels provide traceability to `specs/001-git-backed-collections/spec.md`.
- Run the applicable focused Vitest coverage and quickstart scenarios as implementation proceeds; test-writing tasks are not enumerated because the feature specification does not explicitly request them.
