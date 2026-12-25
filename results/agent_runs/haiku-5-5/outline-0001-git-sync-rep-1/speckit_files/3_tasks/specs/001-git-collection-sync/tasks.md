# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-collection-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `plan.md` (Testing, Project Structure) and `research.md` R15 explicitly require colocated Vitest tests, and AGENTS.md requires unit tests for utilities and business logic. Test tasks are marked `(test)` in their description where the test is a separate file.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1 to P3) so each story can be implemented and tested independently after the Foundational phase.

**Citation convention**: Constrained fields are cited as `data-model.md` `Entity.field`. The canonical rule lives in `data-model.md`. Tasks state only what they add.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US9)
- Include exact file paths in descriptions

## Path Conventions

- Server: `server/` (models, migrations, policies, presenters, routes, commands, queues, utils)
- Shared: `shared/types/`
- Client: `app/` (models, stores, scenes, components)
- Mocks: `__mocks__/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and shared types used by every later phase

- [ ] T001 Add `isomorphic-git` as a server dependency in `package.json` and run `yarn install` to update `yarn.lock` (research.md R1)
- [ ] T002 [P] Add the `GitSync` value to `TeamPreference` in `shared/types/team.ts` with default on, stored in the existing preferences JSON with no migration (data-model.md `Revision` and `Changes to existing models` table, research.md R13)
- [ ] T003 [P] Create `shared/types/collectionGit.ts` with enums and shapes shared with the client: provider, direction, run kind and run status. Implements `data-model.md` `CollectionGitLink.provider`, `CollectionGitLink.direction`, `GitSyncRun.kind` and `GitSyncRun.status`
- [ ] T004 [P] Add the event names `collections.git_link_created`, `collections.git_link_updated`, `collections.git_link_deleted` and `collections.git_sync_completed` to the existing event type union in `server/types.ts` (contracts/collection-git-links-api.md Events, FR-039)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared Git helpers, authorization, presenter and the durable per-link queue. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [ ] T005 Generate migration `add-collection-git-links` with `yarn sequelize migration:create --name=add-collection-git-links` and implement `collection_git_links` in the generated `server/migrations/<ts>-add-collection-git-links.js`, with the unique `collectionId` index and a reversible down step. Implements `data-model.md` `CollectionGitLink.collectionId` (unique) and all `CollectionGitLink` columns
- [ ] T006 [P] Generate migration `add-git-sync-runs` in `server/migrations/<ts>-add-git-sync-runs.js` with the drain index `(linkId, status, sequence)`, unique `(linkId, sequence)` and the unique partial index `(linkId, deliveryId)` where `deliveryId` is not null. Implements `data-model.md` `GitSyncRun.sequence` and `GitSyncRun.deliveryId`
- [ ] T007 [P] Generate migration `add-document-git-files` in `server/migrations/<ts>-add-document-git-files.js` with unique `(linkId, documentId)`, `(linkId, pendingCommitAt)` and `(linkId, path)`. Implements `data-model.md` `DocumentGitFile.documentId`
- [ ] T008 Create the `CollectionGitLink` Sequelize model in `server/models/CollectionGitLink.ts` with `@Encrypted` on `repositoryUrlEncrypted`, `token` and `webhookSecret`, and with the model-level validation for `data-model.md` `CollectionGitLink.folder`, `CollectionGitLink.branch` and `CollectionGitLink.repositoryUrl`. Implements `CollectionGitLink.token` (omit rule) and the state transitions in `data-model.md` `CollectionGitLink` (pausedAt, deletedAt)
- [ ] T009 [P] Create the `GitSyncRun` model in `server/models/GitSyncRun.ts` with JSONB `commits`, `warnings` and `error`. Implements `data-model.md` `GitSyncRun.kind`, `GitSyncRun.status`, `GitSyncRun.sequence` and `GitSyncRun.deliveryId`
- [ ] T010 [P] Create the `DocumentGitFile` model in `server/models/DocumentGitFile.ts`. Implements `data-model.md` `DocumentGitFile.documentId`, `DocumentGitFile.path`, `DocumentGitFile.pendingCommitAt` and `DocumentGitFile.conflictPath`
- [ ] T011 Register the three models in `server/models/index.ts`
- [ ] T012 [P] Add `server/models/CollectionGitLink.test.ts` (test): encrypted columns round-trip, token and webhook secret are stored as ciphertext, and values are read back after reloading the model from the database. Covers `data-model.md` `CollectionGitLink.token`

### Shared Git helpers

- [ ] T013 [P] Create `server/utils/git/redact.ts` to strip tokens, embedded credentials and token text from URLs, errors and response messages, with `server/utils/git/redact.test.ts` (test). Used for `data-model.md` `CollectionGitLink.lastError`, the sync panel, logs and FR-040. Testing with nested credentials and token text in a response message is required
- [ ] T014 [P] Create `server/utils/git/frontMatter.ts` to parse optional YAML front matter with `js-yaml`, read `title` and `outline_id`, and write `outline_id` (research.md R6, FR-019), with `server/utils/git/frontMatter.test.ts` (test). Invalid front matter returns a plain-Markdown result with a warning (spec.md Edge Cases)
- [ ] T015 [P] Create `server/utils/git/pathMapping.ts` to map the document tree to repository paths under the folder: `index.md` as the parent of its folder, and file-name disambiguation for same-title collisions. Paths outside the folder return no path. Implements `data-model.md` `CollectionGitLink.folder` and `DocumentGitFile.path`. Add `server/utils/git/pathMapping.test.ts` (test)
- [ ] T016 [P] Create `server/utils/git/provider.ts` for provider detection from headers, GitHub `X-Hub-Signature-256`, GitLab `X-Gitlab-Token`, and Gitea/Gogs `X-Gitea-Signature` or `X-Gogs-Signature` verification with `crypto.timingSafeEqual`, and delivery ID extraction (research.md R4, R5; contracts/git-webhook.md). Add `server/utils/git/provider.test.ts` (test) with wrong-signature cases. Implements `data-model.md` `CollectionGitLink.provider`
- [ ] T017 [P] Create the fake Git transport in `__mocks__/gitTransport.ts` (plan.md Project Structure) that serves refs, trees, blobs and commits from in-memory fixtures for unit tests
- [ ] T018 Create `server/utils/git/client.ts`, a wrapper around `isomorphic-git` with a custom HTTP client that delegates to `server/utils/fetch.ts` with `allowPrivateIPAddress: true` and `allowMetaIPAddress: false`. Token goes into the `Authorization` header only. Export functions for test connection, reading refs, reading trees and blobs at a commit, ancestry checks and committing with `Promise.allSettled` for batched reads (research.md R1, R2; AGENTS.md retryable-task rule). Implements `data-model.md` `CollectionGitLink.repositoryUrl` and `CollectionGitLink.token`
- [ ] T019 [P] Add `server/utils/git/client.test.ts` (test) using the fake transport: a link to `169.254.169.254` is refused, a private-network host is allowed, and the token does not appear in thrown errors or logged URLs (quickstart.md Scenario 9)
- [ ] T020 [P] Create `server/utils/git/featureGate.ts` with a helper that reads the workspace `GitSync` preference, with `server/utils/git/featureGate.test.ts` (test). Defaults to on when the preference is absent (research.md R13)

### Authorization, presentation and queue

- [ ] T021 Create `server/policies/collectionGitLink.ts` with `read` and `manage` abilities on the collection, and register it in `server/policies/index.ts` (contracts/collection-git-links-api.md Authorization, FR-035)
- [ ] T022 [P] Add `server/policies/collectionGitLink.test.ts` (test): read-only users cannot manage, and managers can manage
- [ ] T023 Create `server/presenters/collectionGitLink.ts` with the public shape from contracts/collection-git-links-api.md `info`. Strips token, webhook secret and credentials from `repositoryUrl`. Includes `webhookSecret` only for managers, includes owner, `paused` and `enabled`. Implements `data-model.md` `CollectionGitLink.repositoryUrl` for display
- [ ] T024 Create `server/commands/gitSyncRunProcessor.ts`: a per-link lock on `Redis.ephemeralClient` with extension and release, draining queued runs in `sequence` order, status transitions `queued → running → succeeded | failed | paused | discarded`, and a handler registry keyed by run kind that the user-story phases fill in. Queued runs stay queued when the feature gate is off. Implements `data-model.md` `GitSyncRun.status` and `GitSyncRun.sequence` (research.md R3)
- [ ] T025 [P] Create `server/queues/tasks/GitSyncDrainTask.ts` that drains one link's runs through `gitSyncRunProcessor`, with `server/queues/tasks/GitSyncDrainTask.test.ts` (test) covering in-order draining
- [ ] T026 Register `GitSyncDrainTask` with the existing task registry used by the queue

**Checkpoint**: Foundation ready. Schema, models, Git helpers, policy, presenter and the durable queue exist. User story implementation can now begin.

---

## Phase 3: User Story 1 - Link a collection to a repository folder (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a folder of a branch, tests the connection, saves, sees the webhook address and secret, and gets a first full import from the branch head as a sync run.

**Independent Test**: Link a collection to a test repository folder that contains a few Markdown files. Run Test connection with a correct token (success inline) and a wrong token (status code and server message, no token). Save, then confirm one document per file with the right titles and nesting, and a finished `import` sync run.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T027 [P] [US1] Add route tests in `server/routes/api/collectionGitLinks/collectionGitLinks.test.ts` for `info` (404 without a link, no secrets for any caller), `create` (201 with `webhookSecret` once, 409 on a second link, 400 with status and message and no token on a failed connection test) and `testConnection` (`ok: false` with status and message, token not echoed)
- [ ] T028 [P] [US1] Add `server/commands/gitLinkCreator.test.ts` (test): link is stored with encrypted fields, first import run with `kind: "import"` is queued, and the link is not created when the connection test fails

### Implementation for User Story 1

- [ ] T029 [P] [US1] Create zod request schemas in `server/routes/api/collectionGitLinks/schema.ts` for `info`, `create` and `testConnection`. Enforce `data-model.md` `CollectionGitLink.folder` (default `docs/`), `CollectionGitLink.branch`, `CollectionGitLink.repositoryUrl` and `CollectionGitLink.token` (token optional only when the URL embeds credentials)
- [ ] T030 [US1] Create `server/commands/gitLinkCreator.ts`: run the connection test through `client.ts`, then in one transaction create the link (encrypted URL, token and webhook secret for GitHub, GitLab and Gitea, derived `serverUrl`), enqueue the first import run, and record `collections.git_link_created`. Enforces `data-model.md` `CollectionGitLink.collectionId`. Schedules the drain task in `afterCommit` non-fatally
- [ ] T031 [US1] Create `server/commands/gitInboundApplier.ts` import mode: read the branch head tree under the folder, skip non-Markdown and non-image files with a warning (LFS, submodules), parse each file with `frontMatter.ts`, and create documents in the linked collection through `server/commands/documentCreator.ts` with the link owner as actor. Map each file in `DocumentGitFile` with `path`, `lastSyncedCommit` and `lastSyncedBlobSha`. Implements `data-model.md` `DocumentGitFile.documentId` and `DocumentGitFile.path`. Converts Markdown through the existing import path (research.md R7). Index files become parent documents
- [ ] T032 [US1] In `server/commands/gitInboundApplier.ts`, read relative image paths at the same commit and copy absolute image URLs as attachments through the existing attachment path. A failed image is recorded in the run's `warnings` and does not stop the page (FR-022, spec.md Edge Cases)
- [ ] T033 [US1] Register the `import` handler in `server/commands/gitSyncRunProcessor.ts`. On completion, record `commitReached`, `filesChanged`, `warnings`, `startedAt` and `finishedAt`, store `lastSyncedCommit` on the link, and record `collections.git_sync_completed` (FR-007, FR-039)
- [ ] T034 [US1] Implement the `create` and `testConnection` handlers in `server/routes/api/collectionGitLinks/collectionGitLinks.ts` as thin RPC handlers that call `gitLinkCreator.ts`. Add `info` with the presenter. Authorize through `server/policies/collectionGitLink.ts`. Use the rate limiter on `testConnection`
- [ ] T035 [US1] Add `server/routes/api/collectionGitLinks/index.ts` and register the routes in the API router
- [ ] T036 [P] [US1] Create the MobX model `app/models/CollectionGitLink.ts` for the presenter output
- [ ] T037 [P] [US1] Create `app/stores/CollectionGitLinksStore.ts` with fetches through `CoalescedFetch` and actions for create, update and test connection
- [ ] T038 [US1] Create `app/scenes/CollectionGit/CollectionGitSettings.tsx`: provider, repository URL, optional token, branch, folder (default `docs/`) and direction. Show inline Test connection success or failure, and show the webhook address and secret after save. Hide the form from users without manage permission. Mount it from the collection settings in `app/components/Collection/CollectionEdit.tsx`
- [ ] T039 [P] [US1] Add `app/scenes/CollectionGit/CollectionGitSettings.test.tsx` (test) covering the success and failure display, and that the token is not shown after save

**Checkpoint**: User Story 1 is functional and testable. Linking and first import work end to end. This is the MVP.

---

## Phase 4: User Story 2 - Git pushes update the collection (Priority: P1)

**Goal**: A push to the linked branch updates, creates and archives documents under the folder within seconds, with no Outline account needed by the pusher.

**Independent Test**: Push a commit that adds one file, edits another and removes a third under the linked folder. Confirm the collection reflects exactly those three changes, with pushes to other branches and changes outside the folder ignored.

### Tests for User Story 2 ⚠️

- [ ] T040 [P] [US2] Add `server/routes/api/collectionGitLinks/webhook.test.ts` (test): wrong GitHub, GitLab and Gitea signatures return 401 and change nothing; unknown link returns 404; other branch and out-of-folder pushes return 202 `ignored`; a repeated delivery ID returns `duplicate: true`; the rate limiter returns 429
- [ ] T041 [P] [US2] Add `server/commands/gitInboundApplier.test.ts` cases for add, modify and remove. Two pushes in quick succession are applied in order, and the final content matches the last push (User Story 2 scenario 6). Generic requests with an unverifiable commit leave a warning and apply nothing

### Implementation for User Story 2

- [ ] T042 [US2] Create `server/routes/api/collectionGitLinks/webhook.ts` for `POST collectionGitLinks.webhook/:linkId` with raw-body reading before JSON parsing, rate limiting keyed on link and client IP, provider detection and verification via `provider.ts`, and branch and folder relevance checks. In a transaction, lock the link row, take the next `CollectionGitLink.nextSequence`, and write a `GitSyncRun` with `status: "queued"`. Use `GitSyncRun.deliveryId` for de-duplication. Schedule the drain in `afterCommit` non-fatally. Respond `202` as in contracts/git-webhook.md. Implements `data-model.md` `GitSyncRun.deliveryId` and `CollectionGitLink.branch`
- [ ] T043 [US2] Mount the webhook route without JSON body parsing in `server/routes/api/collectionGitLinks/index.ts`, so HMAC signatures are computed over raw bytes (research.md R5)
- [ ] T044 [US2] Add generic request verification to `server/utils/git/client.ts` and `server/commands/gitInboundApplier.ts`: confirm `after` exists on the linked branch and that `before` and `after` are reachable from it, then ignore and warn when a claim fails (contracts/git-webhook.md Generic request verification, FR-014)
- [ ] T045 [US2] Implement the `push` handler in `server/commands/gitInboundApplier.ts`: for each commit in order, apply added and modified files under the folder at their content at that commit through `documentUpdater.ts` (which uses `DocumentHelper.applyToState`, so open editors update live, FR-024) or `documentCreator.ts`. Archive documents for removed files. Ignore files outside the folder. Store `DocumentGitFile.path` and blob SHA. Invalid front matter creates a plain document with a warning
- [ ] T046 [US2] Handle force-pushes in `server/commands/gitInboundApplier.ts`: use the commits reachable from the branch head at processing time, do not replay rewritten history, and record the commit reached in `commitReached` (spec.md Edge Cases)
- [ ] T047 [US2] Register the `push` handler in `server/commands/gitSyncRunProcessor.ts`

**Checkpoint**: User Story 2 is functional. Pushes update the collection and are processed in order. Story 1 still works.

---

## Phase 5: User Story 3 - Outline edits are committed to Git (Priority: P1)

**Goal**: Publishing, editing, moving, archiving or deleting a document in a two-way link commits its file to the linked branch, at most once per document per 60 seconds, with the editor as author and "Outline" as committer.

**Independent Test**: Edit a page in a two-way linked collection, wait for the debounce window, and confirm one commit on the linked branch contains the file with the new content, the editor's name and email as author, and "Outline" as committer. Several quick edits produce one commit with the latest content.

### Tests for User Story 3 ⚠️

- [ ] T048 [P] [US3] Add `server/queues/processors/GitSyncDocumentProcessor.test.ts` (test): events set `DocumentGitFile.pendingCommitAt` to now + 60 seconds, a later edit does not reset it, from-Git-only links and a disabled feature gate are skipped
- [ ] T049 [P] [US3] Add `server/commands/gitOutboundCommitter.test.ts` (test): one commit per due batch with the latest content, editor as author and "Outline" as committer, `outline_id` written on the first commit (FR-028), echo SHA recorded so the webhook skips it (R4), and a failed push leaves `pendingCommitAt` set (FR-032)
- [ ] T050 [P] [US3] Add `server/commands/gitDocumentMover.test.ts` (test): a move within the folder moves the file, a move outside the folder removes the file, and an archive or delete removes the file and then the mapping

### Implementation for User Story 3

- [ ] T051 [US3] Create `server/queues/processors/GitSyncDocumentProcessor.ts` listening for `documents.publish`, `documents.update`, `documents.move`, `documents.archive`, `documents.delete` and `documents.restore` for linked collections. Create or find the `DocumentGitFile` row and set `pendingCommitAt` to now + 60 seconds only when it is null. Schedule `GitSyncOutboundTask` in `afterCommit` non-fatally, and skip when the feature gate is off or the link is from-Git-only. Implements `data-model.md` `DocumentGitFile.pendingCommitAt` and `CollectionGitLink.direction`
- [ ] T052 [US3] Create `server/queues/tasks/GitSyncOutboundTask.ts` that loads one link's `DocumentGitFile` rows with `pendingCommitAt <= now` using the `(linkId, pendingCommitAt)` index, then commits all due documents in one commit through `gitOutboundCommitter.ts` under the per-link lock. Reschedules the rest
- [ ] T053 [US3] Create `server/commands/gitOutboundCommitter.ts`: generate Markdown through the existing export converters (research.md R7), add `outline_id` front matter on first commit (FR-028), place files with `pathMapping.ts`, and commit with the editor's name and email as author and `Outline` as committer (FR-029). Record the commit SHA on the `GitSyncRun` with `kind: "outbound"`, set `lastSyncedCommit` and clear `pendingCommitAt` after success. Implements `data-model.md` `CollectionGitLink.folder`
- [ ] T054 [US3] Handle push races and retries in `server/commands/gitOutboundCommitter.ts`: if the branch moved, rebuild the commit on the new head and push again within a retry budget. Read blobs with `Promise.allSettled` before any retry. A remaining failure is stored in the run `error` (request and response, redacted) and leaves `pendingCommitAt` set so no Outline change is lost (FR-032)
- [ ] T055 [US3] Create `server/commands/gitDocumentMover.ts` to move files for Outline moves within the folder, remove files for moves outside the folder or archives and deletes, and delete each `DocumentGitFile` after its removal is committed. Delete mappings per document with request context so downstream processors see the events (AGENTS.md bulk deletion rule, FR-030, FR-039). Implements `data-model.md` `DocumentGitFile.documentId`
- [ ] T056 [US3] Skip echo commits in `server/commands/gitInboundApplier.ts`: commits whose SHA Outline recorded in `GitSyncRun.commits` are not re-applied when they come back through a webhook (research.md R4)
- [ ] T057 [US3] Register the `outbound` handler in `server/commands/gitSyncRunProcessor.ts`
- [ ] T058 [P] [US3] Show the read-only notice in `app/scenes/Document/components/Document.tsx` when the document's collection link is from-Git-only, explaining that changes are made in Git (FR-033, spec.md User Story 3 scenario 6). Read the direction through `CollectionGitLinksStore` with a narrow selector

**Checkpoint**: User Story 3 is functional. Outline edits reach the branch within the debounce window.

---

## Phase 6: User Story 4 - Renames and moves in Git keep the same document (Priority: P2)

**Goal**: A file pushed at a new path with an `outline_id` for a document in the same collection updates that document in place and moves it, keeping history, comments, stars and inbound links.

**Independent Test**: Create a document with a comment and a star, commit its file with its `outline_id`, rename the file in a push, and confirm the same document now sits at the new path with its comment, star and inbound links intact.

### Tests for User Story 4 ⚠️

- [ ] T059 [P] [US4] Add cases to `server/commands/gitInboundApplier.test.ts`: a matching `outline_id` in the same collection updates and moves the same document ID, a non-matching ID creates a new document and leaves the other document unchanged, and an ID from another collection creates a new document (spec.md Edge Cases)

### Implementation for User Story 4

- [ ] T060 [US4] In `server/commands/gitInboundApplier.ts`, resolve identity by `outline_id` against documents in the linked collection only, then update in place through `documentUpdater.ts` and move through `server/commands/documentMover.ts`. Never recreate the document. Implements `data-model.md` `DocumentGitFile.documentId` and `DocumentGitFile.path` (FR-020, FR-021, SC-003)
- [ ] T061 [US4] In `server/commands/gitDocumentMover.ts`, update `DocumentGitFile.path` after a Git-side move so the mapping stays unique per document, and keep the link's sequence order on the move (research.md R3)

**Checkpoint**: User Story 4 is functional. Git-side renames keep document identity.

---

## Phase 7: User Story 5 - Readers see the sync status and where to propose changes (Priority: P2)

**Goal**: Anyone who can read a linked collection, and anonymous public share visitors, see a "Synced with Git" badge. Clicking it opens a sync panel with recent runs, the webhook address, the owner and the last error with credentials removed.

**Independent Test**: Open a linked collection as a viewer and on its public share link. Confirm the badge and panel show the same information and that no token, webhook secret or credential appears on the page.

### Tests for User Story 5 ⚠️

- [ ] T062 [P] [US5] Extend `server/routes/api/collectionGitLinks/collectionGitLinks.test.ts` for `syncRuns`: pagination with `limit` 1 to 50 (default 20), read ability required, and `error` with credentials removed (FR-010, FR-040)
- [ ] T063 [P] [US5] Extend `server/routes/api/shares/shares.test.ts` so the public share response includes only the badge fields (repository without credentials, branch, last synced commit and time, Open in Git link) and no secret (FR-011, SC-007)

### Implementation for User Story 5

- [ ] T064 [US5] Implement `syncRuns` in `server/routes/api/collectionGitLinks/collectionGitLinks.ts` with pagination, `read` authorization and the run presenter, redacting `error` through `redact.ts`. Implements `data-model.md` `CollectionGitLink.lastError` (contracts/collection-git-links-api.md `syncRuns`)
- [ ] T065 [US5] Add the badge fields to the public share response in `server/routes/api/shares/shares.ts` through a presenter that exposes no secrets
- [ ] T066 [P] [US5] Create `app/components/GitSyncBadge.tsx` with the "Synced with Git" badge and an Open in Git link. Its props contain no secrets, so it is safe on public shares
- [ ] T067 [US5] Create `app/scenes/CollectionGit/CollectionGitSyncPanel.tsx` with recent runs, the webhook address, the owner, the last error with its request and response, and the paused state. Mount the badge in the collection header from `app/scenes/Collection/index.tsx`
- [ ] T068 [P] [US5] Mount `GitSyncBadge` on the public share page in `app/scenes/Shared/` (FR-009). Use the public-safe fields from T065 only

**Checkpoint**: User Story 5 is functional. Badge and panel are visible to readers and to public visitors without secrets.

---

## Phase 8: User Story 6 - Git authorship is shown in Outline and the other way round (Priority: P2)

**Goal**: A pushed commit whose author email matches an active workspace member is attributed to that member. An unmatched email is attributed to the link owner, labelled "via Git" with the commit author's name.

**Independent Test**: Push one commit from a workspace member's email in a different letter case and one from an unknown email. The first revision shows the member. The second shows the link owner labelled "via Git" with the commit author's name.

### Tests for User Story 6 ⚠️

- [ ] T069 [P] [US6] Add cases to `server/commands/gitInboundApplier.test.ts`: a matching email in another letter case attributes to the member, an unknown email attributes to the owner with `sourceMetadata` `{ via: "git", authorName }`, and a member removed after the push is not used (spec.md Edge Cases)

### Implementation for User Story 6

- [ ] T070 [US6] In `server/commands/gitInboundApplier.ts`, match the commit author email case-insensitively against active members of the workspace at apply time. Store `authorName` and `authorEmail` on each entry of `GitSyncRun.commits`. Apply the change with the matched member as actor, or with the link owner otherwise (FR-025, FR-023). Implements `data-model.md` `GitSyncRun.commits`
- [ ] T071 [US6] Pass `sourceMetadata` `{ via: "git", authorName }` through `server/commands/documentUpdater.ts` to the existing `Revision.sourceMetadata` field, extending the command signature only if needed. Implements `data-model.md` `Revision` (FR-026)

**Checkpoint**: User Story 6 is functional. Revision history and activity show the right author.

---

## Phase 9: User Story 7 - Conflicting edits are kept, not lost (Priority: P2)

**Goal**: When a file changed in Git since the last sync and Outline has a pending change for that document, Outline commits its version as `<name>.outline-conflict.md` beside the file, leaves the Git file unchanged and shows a conflict notice until it is resolved or dismissed.

**Independent Test**: Change a file in Git after the last sync, then edit the same document in Outline before the next commit. Confirm both versions exist afterwards and the notice is shown.

### Tests for User Story 7 ⚠️

- [ ] T072 [P] [US7] Add conflict cases to `server/commands/gitOutboundCommitter.test.ts`: a changed blob leads to a `.outline-conflict.md` commit with the Git file unchanged, `conflictPath` set, and both versions present (SC-011)
- [ ] T073 [P] [US7] Add a route test to `server/routes/api/collectionGitLinks/collectionGitLinks.test.ts` for `dismissConflict`: it requires manage and sets `conflictDismissedAt`

### Implementation for User Story 7

- [ ] T074 [US7] In `server/commands/gitOutboundCommitter.ts`, compare the blob SHA at the branch head with `DocumentGitFile.lastSyncedBlobSha` before committing. On mismatch, write the Outline version to `<name>.outline-conflict.md`, leave the Git file unchanged and set `DocumentGitFile.conflictPath` (research.md R11, FR-031)
- [ ] T075 [US7] In `server/commands/gitInboundApplier.ts`, clear `conflictPath` when the conflict copy is removed from the repository, and do not re-show a notice after `conflictDismissedAt` is set. Implements `data-model.md` `DocumentGitFile.conflictPath`
- [ ] T076 [US7] Implement the `dismissConflict` handler in `server/routes/api/collectionGitLinks/collectionGitLinks.ts` (contracts/collection-git-links-api.md) with manage authorization, and set `conflictDismissedAt` through a command
- [ ] T077 [P] [US7] Create `app/components/GitConflictNotice.tsx` and show it on documents with an open conflict until resolved or dismissed. Dismiss calls `dismissConflict` through `CollectionGitLinksStore`

**Checkpoint**: User Story 7 is functional. No Outline content is lost in conflicts.

---

## Phase 10: User Story 8 - Ownership and takeover of a link (Priority: P3)

**Goal**: A link whose owner is suspended or lost manage permission is paused and writes nothing. Another manager can take over. Managers can change settings or unlink, and unlinking keeps all documents.

**Independent Test**: Suspend the owner and confirm the link pauses and no changes apply under their account. Take over as another manager and confirm syncing resumes. Unlink and confirm documents remain.

### Tests for User Story 8 ⚠️

- [ ] T078 [P] [US8] Add `server/commands/gitLinkUpdater.test.ts` (test): changing `branch` or `folder` enqueues an import, `takeOver` sets the owner and clears `pausedAt`, `rotateToken` resumes a link stopped on an auth error, and `delete` discards queued runs and keeps documents
- [ ] T079 [P] [US8] Add an owner-authority test to `server/commands/gitSyncRunProcessor.test.ts` (test): a suspended owner pauses the run and nothing is written (SC-006)

### Implementation for User Story 8

- [ ] T080 [US8] Create `server/commands/gitLinkUpdater.ts` with `update` (any manager, re-encrypts changed URL or token), `rotateToken`, `takeOver` and `delete`. `delete` sets `CollectionGitLink.deletedAt`, marks queued runs `discarded`, and deletes `DocumentGitFile` rows per document with request context. Implements `data-model.md` `CollectionGitLink.deletedAt` and `CollectionGitLink.ownerId`
- [ ] T081 [US8] Add the owner-authority check to `server/commands/gitSyncRunProcessor.ts` and `server/queues/tasks/GitSyncOutboundTask.ts` before any write (research.md R12). An owner who is not an active, non-suspended manager sets `CollectionGitLink.pausedAt`, marks the run `paused` and writes nothing (FR-037)
- [ ] T082 [US8] Implement `update`, `rotateToken`, `takeOver` and `delete` in `server/routes/api/collectionGitLinks/collectionGitLinks.ts` as thin handlers over `gitLinkUpdater.ts`, with the request schemas in `server/routes/api/collectionGitLinks/schema.ts` that repeat the `data-model.md` `CollectionGitLink.repositoryUrl` and `CollectionGitLink.token` rules through the shared schema. Record `collections.git_link_updated` and `collections.git_link_deleted`
- [ ] T083 [P] [US8] Add Take over and owner display to `app/scenes/CollectionGit/CollectionGitSyncPanel.tsx` when the link is paused. Add an Unlink control and the edit form to `app/scenes/CollectionGit/CollectionGitSettings.tsx`, visible only to managers

**Checkpoint**: User Story 8 is functional. Ownership, takeover and unlink behave as specified.

---

## Phase 11: User Story 9 - Workspace admins control the feature (Priority: P3)

**Goal**: An admin turns Git sync off for the workspace. With it off, nothing syncs in either direction, link controls are unavailable and pushes are queued, not dropped. Turning it back on processes the queue in order.

**Independent Test**: Turn the workspace toggle off, push to a linked branch and edit a linked document, and confirm neither syncs. Turn it back on and confirm the pending changes apply.

### Tests for User Story 9 ⚠️

- [ ] T084 [P] [US9] Extend `server/routes/api/collectionGitLinks/webhook.test.ts` and `collectionGitLinks.test.ts`: with the feature off, a push is queued rather than dropped, mutating endpoints return `400` with `errorCode: "git_sync_disabled"`, and read endpoints return the link with `enabled: false`
- [ ] T085 [P] [US9] Add a case to `server/queues/tasks/GitSyncDrainTask.test.ts`: queued runs left while the feature is off are applied in order after it is turned back on (spec.md User Story 9 scenario 2)

### Implementation for User Story 9

- [ ] T086 [US9] Apply the feature gate from `server/utils/git/featureGate.ts`: mutating handlers in `server/routes/api/collectionGitLinks/collectionGitLinks.ts` return `400` with `git_sync_disabled`; `webhook.ts` queues but does not drain; `GitSyncDocumentProcessor.ts` and outbound scheduling are skipped (FR-008)
- [ ] T087 [US9] Add the `GitSync` toggle for admins to `app/scenes/Settings/Preferences.tsx`, and disable link controls in `app/scenes/CollectionGit/CollectionGitSettings.tsx` and `app/scenes/CollectionGit/CollectionGitSyncPanel.tsx` when it is off

**Checkpoint**: User Story 9 is functional. Every story now works and the workspace switch controls all of them.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Quality, security and end-to-end validation across stories

- [ ] T088 [P] Add JSDoc with description, `@param`, `@return` and `@throws` where applicable to every exported function and class in `server/utils/git/`, `server/commands/gitSync*.ts`, `server/commands/gitLink*.ts`, `server/commands/gitInboundApplier.ts`, `server/commands/gitOutboundCommitter.ts`, `server/commands/gitDocumentMover.ts`, `server/queues/` Git files and `shared/types/collectionGit.ts` (AGENTS.md Documentation)
- [ ] T089 [P] Add `app/components/GitSyncBadge.test.tsx` and `app/components/GitConflictNotice.test.tsx` (test) covering the no-secret props contract and the dismiss path
- [ ] T090 [P] Check that new UI strings use US English, full sentences without comma-joined sentences, and no manually added translation strings (AGENTS.md)
- [ ] T091 Verify that every event in contracts/collection-git-links-api.md Events and in FR-039 is emitted with the required fields (link, commit, files changed, duration)
- [ ] T092 Verify that tokens, webhook secrets and embedded credentials never reach logs, error messages or the sync panel across all error paths (FR-038, FR-040), using `redact.ts`
- [ ] T093 Security review of the private-network opt-in (research.md R2): metadata addresses are blocked, only managers can set the URL, the recorded host is shown, and the risk is noted for sign-off
- [ ] T094 Run `yarn lint`, `yarn format` and `yarn tsc`, then the test paths listed in quickstart.md (`server/utils/git`, `server/commands/gitSync`, `server/queues/tasks/GitSync`, `server/routes/api/collectionGitLinks`, `app/scenes/CollectionGit`)
- [ ] T095 Run quickstart.md Scenarios 1 to 10 through the `verify-outline` skill against a local git smart-HTTP server and record the evidence
- [ ] T096 Measure sync time against a repository of several thousand Markdown files under the folder (plan.md Scale/Scope, SC-001) and record the result in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 11)**: All depend on Foundational. P1 stories (US1, US2, US3) come first, then P2 (US4 to US7), then P3 (US8, US9)
- **Polish (Phase 12)**: Depends on the user stories that are in scope

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent. This is the MVP
- **US2 (P1)**: Starts after Foundational. Its tests create a link with the Foundational fixtures, so it does not need the US1 UI. It reuses `gitInboundApplier.ts` created in US1
- **US3 (P1)**: Starts after Foundational. Reuses `pathMapping.ts` and `frontMatter.ts`
- **US4 (P2)**: Builds on US2 identity and the applier
- **US5 (P2)**: Independent of the write paths. Reads the link and runs
- **US6 (P2)**: Extends `gitInboundApplier.ts` from US2
- **US7 (P2)**: Extends `gitOutboundCommitter.ts` from US3
- **US8 (P3)**: Extends the run processor and outbound task from Foundational and US3
- **US9 (P3)**: Applies the gate across all stories. Start after the endpoints and processors it gates exist

### Within Each User Story

- Tests are written first and must fail before implementation
- Models before services, services before endpoints, endpoints before client wiring
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel
- Foundational: migrations T006 and T007 in parallel with T005; models T009 and T010 in parallel; helpers T013 to T016 and T019 and T020 in parallel
- Within a story, tests marked [P] and client tasks marked [P] touch different files and can run in parallel
- Different stories can be staffed in parallel once Foundational is done, but US2 to US4 share `gitInboundApplier.ts`, so keep them sequential there

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Route tests in server/routes/api/collectionGitLinks/collectionGitLinks.test.ts (T027)"
Task: "server/commands/gitLinkCreator.test.ts (T028)"

# Launch the client-side tasks together after the server routes exist:
Task: "MobX model app/models/CollectionGitLink.ts (T036)"
Task: "CollectionGitLinksStore in app/stores/CollectionGitLinksStore.ts (T037)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Link a collection, test the connection with a good and a wrong token, save, and confirm the first import
5. Demo or deploy the MVP if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: linking and first import (MVP)
3. US2 and US3: both sync directions (the core value of the feature)
4. US4 to US7: identity, visibility, authorship and conflicts (P2)
5. US8 and US9: ownership and the workspace switch (P3)
6. Polish and end-to-end validation

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Each user story is complete and testable on its own once Foundational is done
- Verify tests fail before implementing
- Commit after each task or logical group
- Do not create new Markdown files outside `specs/` (AGENTS.md)
