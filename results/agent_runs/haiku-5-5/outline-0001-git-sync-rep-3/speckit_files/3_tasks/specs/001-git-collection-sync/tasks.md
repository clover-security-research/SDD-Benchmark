---

description: "Task list for Git-Backed Collections"

---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-collection-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Colocated `*.test.ts` and `*.test.tsx` tasks are included because AGENTS.md requires unit tests for utilities and business logic, and plan.md names the test files and quickstart.md runs them. They are written alongside each implementation and are not a test-first gate, because the feature request does not ask for TDD.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so that each story can be implemented, tested and delivered independently.

**Field citations**: Constrained fields are cited as `data-model.md` `Entity.field`. Tasks state only what they add to or narrow in the canonical rule, and never contradict it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Include exact file paths in descriptions

## Path Conventions

- Server: `server/`, client: `app/`, shared types: `shared/`
- New server modules listed in plan.md Project Structure. Where a task adds a file the plan does not list, it is marked "(added)".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration, and shared type additions used by every later phase

- [ ] T001 Add `isomorphic-git` (1.45.x) and `diff3` (0.0.4) as dependencies in package.json, then run `yarn install` to update yarn.lock (research R1, R8)
- [ ] T002 [P] Add `GIT_SYNC_ALLOW_INSECURE_HTTP` (default false), `GIT_SYNC_COMMITTER_EMAIL` (default `outline@localhost`), `GIT_SYNC_CACHE_DIR` (default under `FILE_STORAGE_LOCAL_ROOT_DIR`/git-sync), `GIT_SYNC_MAX_FILES` and `GIT_SYNC_MAX_BYTES` (values set here, documented in quickstart.md) to server/env.ts (research R3, R7, R10)
- [ ] T003 [P] Add `TeamPreference.GitSync = "gitSync"` to shared/types/team.ts and a default of `true` in `TeamPreferenceDefaults` in shared/constants.ts so existing workspaces are on without a migration (research R13, FR-001)
- [ ] T004 [P] Add optional `git?: { via: "git"; authorName: string }` to `SourceMetadata` in shared/types/attachments.ts for the "via Git" revision label (research R11)
- [ ] T005 [P] Add `GitSyncEvent` with names `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run` to server/types.ts and include it in the `Event` union (research R15, contracts/events.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Spikes that confirm the design, persistence, and the Git, redaction, limit and OKF building blocks shared by all stories

**CRITICAL**: No user story work can begin until this phase is complete

### Spikes (must complete before the dependent story tasks are finalized)

- [ ] T006 Spike isomorphic-git against GitHub, GitLab, Gitea and a self-hosted server: push, depth-limited fetch with `exclude`, and tree walk, with memory measured on a large repository. Record the outcome in the R1 section of specs/001-git-collection-sync/research.md. If a provider fails, record the provider REST fallback for that provider (plan.md Known Unknowns 1)
- [ ] T007 Spike the `ImportTask` output of the OKF import pipeline (server/queues/tasks/OKFAPIImportTask.ts, server/models/ImportTask.ts) to confirm it exposes a per-file identifier that maps to the created document. Record the outcome in the R9 section of specs/001-git-collection-sync/research.md. If it does not, record that mappings will be built from each file's front matter (plan.md Known Unknowns 2)

### Persistence

- [ ] T008 Create the `GitLink` model in server/models/GitLink.ts as a `ParanoidModel` with the fields in `data-model.md` `GitLink` table. Encrypt `accessToken` and `webhookSecret` with `@Encrypted`. Enforce `data-model.md` `GitLink.provider` (enum `github`, `gitlab`, `gitea`, `other`), `data-model.md` `GitLink.direction` (enum `two_way`, `from_git`), `data-model.md` `GitLink.repositoryUrl` (absolute URL, no userinfo, https only unless `GIT_SYNC_ALLOW_INSECURE_HTTP`), `data-model.md` `GitLink.repositoryHost` (pinned host), `data-model.md` `GitLink.branch` (valid Git ref name), `data-model.md` `GitLink.folder` (relative, no `..`, trailing slash) and `data-model.md` `GitLink.accessToken` (null only when the URL has no credentials and the provider is `other`). Add the partial unique index for `data-model.md` `GitLink.collectionId` where `deletedAt IS NULL` and the unique index for `data-model.md` `GitLink.webhookToken`
- [ ] T009 [P] Create the `GitSyncRun` model in server/models/GitSyncRun.ts. Enforce `data-model.md` `GitSyncRun.kind` (`inbound`, `outbound`, `import`), `data-model.md` `GitSyncRun.trigger` (`push`, `generic`, `manual`, `document`, `first_import`), `data-model.md` `GitSyncRun.status` (transitions `queued` to `running` to a terminal state, and `queued` to `canceled`) and `data-model.md` `GitSyncRun.sequence` (unique with `linkId`, monotonic per link). Add the `(linkId, status)` index for the drain query
- [ ] T010 [P] Create the `GitDocumentMapping` model in server/models/GitDocumentMapping.ts. Enforce `data-model.md` `GitDocumentMapping.path` (unique per link among existing rows) and `data-model.md` `GitDocumentMapping.documentId` (mapped at most once per link). Add the unique indexes `(linkId, documentId)` and `(linkId, path)`
- [ ] T011 [P] Create the `GitConflictCopy` model in server/models/GitConflictCopy.ts. Enforce `data-model.md` `GitConflictCopy.conflictPath` (unique per link among unresolved rows) and `data-model.md` `GitConflictCopy.resolvedAt` (set when the conflict file is removed). Add the `(documentId)` partial index where `resolvedAt IS NULL`
- [ ] T012 Register `GitLink`, `GitSyncRun`, `GitDocumentMapping` and `GitConflictCopy` in server/models/index.ts (depends on T008 to T011)
- [ ] T013 Generate the migration with `yarn sequelize migration:create --name=add-git-links` (AGENTS.md) and write it in server/migrations/. It creates the four `git_*` tables, their foreign keys and the indexes from T008 to T011, runs in a transaction, and drops them in reverse order in the down migration. Run `yarn db:migrate` (depends on T008 to T011)
- [ ] T014 Write model tests in server/models/GitLink.test.ts and server/models/GitDocumentMapping.test.ts. Cover the `data-model.md` `GitLink.repositoryUrl`, `data-model.md` `GitLink.folder` and `data-model.md` `GitLink.accessToken` rules, and reload the model from the database to verify the encrypted fields persist (depends on T008, T010)

### Shared utilities

- [ ] T015 [P] Implement credential redaction in server/utils/gitSync/redact.ts with tests in server/utils/gitSync/redact.test.ts. Remove URL userinfo, token values and `Authorization` headers from every outward string, including API responses, run errors, logs and events (research R2, FR-033, FR-037, SC-008)
- [ ] T016 [P] Implement bounded folder-read limits in server/utils/gitSync/limits.ts with tests in server/utils/gitSync/limits.test.ts. Enforce `GIT_SYNC_MAX_FILES` and `GIT_SYNC_MAX_BYTES` while reading, not after buffering, and stop as soon as either limit is reached. Track the aggregate read bytes across entries (research R10, AGENTS.md ZIP rules)
- [ ] T017 [P] Implement OKF front-matter parsing and writing in server/utils/gitSync/okf.ts with tests in server/utils/gitSync/okf.test.ts. Read `title`, `resource` and the `index.md` role, reject non-UTF-8 content, and write `resource` without altering other keys. Reuse `js-yaml` as `OKFHelper` does (FR-016, FR-017, research R7)
- [ ] T018 Implement the HTTP adapter in server/utils/gitSync/http.ts with tests in server/utils/gitSync/http.test.ts. Route every request through server/utils/fetch.ts. Require https unless `GIT_SYNC_ALLOW_INSECURE_HTTP` is set. Allow private addresses only for the link's `data-model.md` `GitLink.repositoryHost`, follow redirects only on that host, and pass credentials as an `Authorization` header (research R2, R3, FR-008)
- [ ] T019 Implement the isomorphic-git wrapper in server/utils/gitSync/client.ts with tests in server/utils/gitSync/client.test.ts. Provide depth-limited clone and fetch into the bare cache at `GIT_SYNC_CACHE_DIR`, tree and blob reads, commit and push, and recreate a missing or corrupt cache. Use the HTTP adapter from T018 and the outcome of spike T006 (depends on T006, T018)

### Policy and presenters

- [ ] T020 Implement the `manageGitLink` ability and read-through-collection check in server/policies/gitLink.ts with tests in server/policies/gitLink.test.ts. Collection managers may manage. Anyone who can read the collection may read (contracts/git-links-api.md authorization summary, FR-038)
- [ ] T021 Implement presenters in server/presenters/gitLink.ts with tests in server/presenters/gitLink.test.ts: `presentGitLinkForReader`, `presentGitLinkForManager` (adds `hasAccessToken` boolean and `webhookSecret`), and `presentGitLinkBadge` (badge fields only). No presenter returns `accessToken`, a credential-bearing URL or a token in an error string (data-model.md Presenter shapes, research R14)
- [ ] T022 Implement Zod request schemas for every `gitLinks.*` endpoint in server/routes/api/gitLinks/schema.ts, validating `data-model.md` `GitLink.provider`, `data-model.md` `GitLink.direction`, `data-model.md` `GitLink.branch` and `data-model.md` `GitLink.folder` (depends on T008)
- [ ] T023 Mount the `gitLinks` router in server/routes/api/gitLinks/index.ts and register it in server/routes/api/index.ts (depends on T022)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Link a collection to a repository folder (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a repository folder, tests the connection, saves, and the first full import creates every Markdown file under the folder as a document.

**Independent Test**: With a test repository containing a folder of Markdown files with OKF front matter, link a new collection, run the test connection, save, and verify that every file under the folder appears as a document in the collection with the correct title and nesting (spec.md US1).

### Tests for User Story 1

- [ ] T024 [P] [US1] Test the create, test and info endpoints in server/routes/api/gitLinks/gitLinks.test.ts, including 409 for a second link, 403 when `gitSync` is off, and the credential-bearing URL case with no separate token (spec.md US1 scenario 3)
- [ ] T025 [P] [US1] Test the link creator in server/commands/gitLinkCreator.test.ts. Cover credential splitting out of the URL, sanitized `data-model.md` `GitLink.repositoryUrl` storage, pinned `data-model.md` `GitLink.repositoryHost`, generated `data-model.md` `GitLink.webhookToken` and `data-model.md` `GitLink.webhookSecret`, and the first import enqueued after commit
- [ ] T026 [P] [US1] Test the first-import task in server/queues/tasks/GitFirstImportTask.test.ts. Cover mappings created for every file, a skipped oversized or non-UTF-8 file recorded with its path, and a failed import that is not reported as completed

### Implementation for User Story 1

- [ ] T027 [US1] Implement the link creator in server/commands/gitLinkCreator.ts. Validate input, move URL credentials into `data-model.md` `GitLink.accessToken` (an explicit token takes precedence and URL credentials are discarded), store the sanitized `data-model.md` `GitLink.repositoryUrl`, set `data-model.md` `GitLink.repositoryHost`, generate `data-model.md` `GitLink.webhookToken` and `data-model.md` `GitLink.webhookSecret`, reject a second link with 409, check `TeamPreference.GitSync`, and create the `GitSyncRun` (`kind` `import`, `trigger` `first_import`) inside a transaction. Schedule the import in `afterCommit` non-fatally (AGENTS.md)
- [ ] T028 [US1] Implement the test-connection handler in server/routes/api/gitLinks/gitLinks.ts. Call the git client's remote reference read through the HTTP adapter and return `{ ok, status, message }` with credentials redacted. Network failures return `ok: false` and `status: null` (contracts/git-links-api.md `gitLinks.test`, FR-007, depends on T015, T018, T019)
- [ ] T029 [US1] Implement the `gitLinks.info` and `gitLinks.create` handlers in server/routes/api/gitLinks/gitLinks.ts as thin routes that call presenters and commands, with `rateLimiter` on `gitLinks.test` (depends on T020, T021, T023, T027, T028)
- [ ] T030 [US1] Implement the first-import task in server/queues/tasks/GitFirstImportTask.ts. Clone the branch head at depth, read every Markdown file under `data-model.md` `GitLink.folder` through the limits in T016 with `Promise.allSettled`, build the OKF zip, create an `Import` with `service` OKF and run `OKFAPIImportTask`. Set `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt` on success, and record `lastError` with the path on failure, all redacted (depends on T006, T007, T016, T019)
- [ ] T031 [US1] Create `GitDocumentMapping` rows for each imported file in the first-import task, using the per-file identifier confirmed by T007, and record `GitDocumentMapping.lastSyncedBlobOid` for each file. Insert in one transaction, reloading the import under a row lock before changing its state (AGENTS.md import rules) (depends on T007, T010, T030)
- [ ] T032 [US1] Record the first-import run as a `GitSyncRun` with `kind` `import` and `data-model.md` `GitSyncRun.status` moving from `queued` to `running` to `succeeded` or `failed`, with `filesChanged` set to the import results (depends on T009, T030)
- [ ] T033 [P] [US1] Create the frontend model in app/models/GitLink.ts and the store in app/stores/GitLinksStore.ts using `KeyedCoalescedFetch` keyed by collection ID (AGENTS.md fetch rules)
- [ ] T034 [US1] Build the create form with test connection, and show the webhook URL and secret once after save, in app/scenes/Collection/components/GitSync/GitSyncForm.tsx. Use styled-components, accessible labels and US English strings (depends on T033)
- [ ] T035 [US1] Add a "Git sync" entry to the collection settings in app/scenes/Collection/ (locate the existing collection options menu) that opens the GitSyncForm for users with manage permission and is hidden for read-only users (depends on T034)
- [ ] T036 [P] [US1] Add colocated tests for the store and form in app/stores/GitLinksStore.test.ts and app/scenes/Collection/components/GitSync/GitSyncForm.test.tsx, covering the shown-once webhook secret and the test-connection failure message (depends on T033, T034)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Git changes appear in Outline (Priority: P1)

**Goal**: A push to the linked branch updates the matching documents within seconds, for any open editor, with no Outline account needed by the contributor.

**Independent Test**: Push a commit that modifies a file under the linked folder and verify that the document content in Outline matches the file at the pushed commit, with no Outline account used by the contributor (spec.md US2).

### Tests for User Story 2

- [ ] T037 [P] [US2] Test the webhook route in server/routes/api/gitLinks/gitLinks.webhook.test.ts. Cover 404 for an unknown token, 401 for a failed GitHub, GitLab or Gitea signature with no document change, 202 for a non-push event, 202 for a non-matching branch, 202 for a disabled workspace setting, and rate-limited generic notifications coalesced
- [ ] T038 [P] [US2] Test the run enqueuer in server/commands/gitSyncRunEnqueuer.test.ts. Cover the per-link sequence under a `GitLink` row lock with `LOCK.NO_KEY_UPDATE` and `lock.of`, and the task scheduled in `afterCommit`
- [ ] T039 [P] [US2] Test the run task in server/queues/tasks/GitSyncRunTask.test.ts. Cover in-order application of two quick pushes (the final content equals the second push), a removed file archived, a generic notification that never reads content or file lists from the payload, and a run failing when an identifier does not resolve on the branch
- [ ] T040 [P] [US2] Test the mapping resolver in server/utils/gitSync/mapping.test.ts, covering a `resource` URL matched to a document in the linked collection only, and a `resource` URL matching nothing creating a new document

### Implementation for User Story 2

- [ ] T041 [US2] Implement the webhook route in server/routes/api/gitLinks/gitLinks.webhook.ts. Mount it unauthenticated at `POST /api/gitLinks.webhook/:webhookToken` with the raw body kept. Look up the link by `data-model.md` `GitLink.webhookToken` (404 if unknown or deleted). Identify the provider from `X-GitHub-Event`, `X-Gitea-Event` or `X-Gitlab-Event`, verify with `validateWebhook` using the matching settings (`hmacSign` false for GitLab), and return 401 on failure. Generic requests read only `before`, `after` and `ref` (contracts/git-webhook.md, research R4, FR-011, FR-012)
- [ ] T042 [US2] Add per-link generic-notification rate limiting with `Redis.ephemeralClient` in server/routes/api/gitLinks/gitLinks.webhook.ts. Excess notifications return 202 and coalesce into the pending run (contracts/git-webhook.md Rate limiting, AGENTS.md)
- [ ] T043 [US2] Implement the run enqueuer in server/commands/gitSyncRunEnqueuer.ts (added). Inside a transaction, lock the `GitLink` row with `LOCK.NO_KEY_UPDATE` and `lock.of` set to `GitLink`, assign the next `data-model.md` `GitSyncRun.sequence`, and insert the run with `data-model.md` `GitSyncRun.status` `queued` and `data-model.md` `GitSyncRun.trigger` `push` or `generic`. Schedule `GitSyncRunTask` in `afterCommit` non-fatally (research R5, FR-015)
- [ ] T044 [US2] Implement the run task in server/queues/tasks/GitSyncRunTask.ts. Hold a Redis `MutexLock` per link, drain queued runs in `data-model.md` `GitSyncRun.sequence` order, and for each run diff the trees from `GitLink.lastSyncedCommit` to the `after` commit with the git client. Read only the changed files under `data-model.md` `GitLink.folder` through the limits in T016 with `Promise.allSettled`. Set `data-model.md` `GitSyncRun.status` to a terminal state and update `GitLink.lastSyncedCommit` (research R5, FR-013, FR-014)
- [ ] T045 [US2] Apply added and modified Markdown files in the run task using the existing `documentCreator` and `documentUpdater` commands under server/commands/, so that `DocumentHelper.applyToState` delivers changes to open editors live (research R12, FR-021). Update `GitDocumentMapping.lastSyncedBlobOid` and `data-model.md` `GitDocumentMapping.path` on each apply (depends on T017, T040, T044)
- [ ] T046 [US2] Archive documents for removed files in the run task through `documentArchiver` or the equivalent archive command, keeping the document recoverable (spec.md US2 scenario 4) (depends on T044)
- [ ] T047 [US2] Implement the mapping resolver in server/utils/gitSync/mapping.ts (plan.md). Match a file's `resource` URL to a document by its trailing identifier, restricted to the linked collection, and resolve to the canonical document `id` before any write (FR-018, FR-019, AGENTS.md slug rule). Use `data-model.md` `GitDocumentMapping.documentId` as the identity source (depends on T010)
- [ ] T048 [US2] Resolve image references in the run task: read relative image paths from the repository at the same commit, and for absolute external URLs require an absolute URL with a hostname before queuing `UploadAttachmentFromUrlTask`. Leave missing relative files empty and record the failure in the run (FR-022, spec.md edge cases, AGENTS.md API import rule) (depends on T044)
- [ ] T049 [US2] Apply every inbound change with the link owner's permissions, not the workspace's, by building the context from `data-model.md` `GitLink.ownerId` and limiting writes to `data-model.md` `GitLink.collectionId` (FR-020) (depends on T044)
- [ ] T050 [US2] Record the run as a `GitSyncRun` with `kind` `inbound` and `filesChanged` entries, and emit the `gitSync.run` event with no credentials (contracts/events.md, FR-035, FR-036) (depends on T044)
- [ ] T051 [US2] Confirm end-to-end latency with the in-process queue: a webhook returns 202 before the repository is read (plan.md Performance Goals, SC-001) (depends on T041, T044)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Outline edits are committed to Git (Priority: P1)

**Goal**: Publishing, editing or moving a document in a two-way linked collection commits its OKF file to the linked branch, debounced to one commit per document per 60 seconds.

**Independent Test**: Edit a document in a two-way linked collection, wait for the debounce period, and verify that a commit appears on the linked branch containing the document's OKF file with the new content (spec.md US3).

### Tests for User Story 3

- [ ] T052 [P] [US3] Test the events processor in server/queues/processors/GitLinkEventsProcessor.test.ts. Cover scheduling for `documents.publish`, `documents.update`, `documents.move` and `documents.archive` only for two-way links with the setting on, the `jobId` of `git-outbound:{linkId}:{documentId}`, and no scheduling for `from_git` links
- [ ] T053 [P] [US3] Test the outbound task in server/queues/tasks/GitOutboundCommitTask.test.ts. Cover one commit for several edits within the window, the latest content committed, the first commit adding `resource`, a move committing a file move, and a no-op after unlink or after the setting is off
- [ ] T054 [P] [US3] Test read-only enforcement for `from_git` links in server/policies/document.test.ts (FR-031, spec.md US3 scenario 4)

### Implementation for User Story 3

- [ ] T055 [US3] Implement the events processor in server/queues/processors/GitLinkEventsProcessor.ts. For `documents.publish`, `documents.update`, `documents.move` and `documents.archive`, find the document's link through `GitDocumentMapping` or the collection, and schedule `GitOutboundCommitTask` with `jobId` `git-outbound:{linkId}:{documentId}` and `delay` 60 seconds, non-fatally (research R6, FR-026). Skip `from_git` links (depends on T010)
- [ ] T056 [US3] Implement the outbound task in server/queues/tasks/GitOutboundCommitTask.ts. On fire, reload the link and document and exit without effect if the link is deleted, the direction is no longer `two_way` (`data-model.md` `GitLink.direction`), or `TeamPreference.GitSync` is off. Otherwise render the latest content with `resource` (added on the first commit, `${team.url}${document.path}` as OKFHelper does) and commit with the editor's name and email as author and `Outline` as committer, using `GIT_SYNC_COMMITTER_EMAIL` (research R7, FR-027, FR-028, depends on T017, T019, T055)
- [ ] T057 [US3] Push the outbound commit in the outbound task. On a non-fast-forward rejection, run an inbound sync through `GitSyncRunTask` and retry once; a second rejection records a failed run (research R7) (depends on T044, T056)
- [ ] T058 [US3] Commit moves in the outbound task: when `documents.move` arrives, compute the new path from the collection tree and commit the file move, updating `data-model.md` `GitDocumentMapping.path` in the same transaction (spec.md US3 scenario 3, depends on T056)
- [ ] T059 [US3] Record each outbound commit as a `GitSyncRun` with `kind` `outbound` and `trigger` `document`, and set `GitDocumentMapping.lastSyncedBlobOid` after a successful push. Do not emit additional document events (contracts/events.md Document events, depends on T009, T056)
- [ ] T060 [US3] Enforce `from_git` read-only in server/policies/document.ts for user-initiated writes only, so that the Git apply path in GitSyncRunTask is not blocked. Reject create, update, move, archive and publish with the existing authorization error (FR-031, FR-043, depends on T054)
- [ ] T061 [US3] Show documents in a `from_git` collection as read-only in the editor and the document header in app/scenes/Document/ (locate the existing editable state check), with an accessible explanation of why (FR-031, depends on T060)

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work independently

---

## Phase 6: User Story 4 - Renames and moves in Git keep document history (Priority: P2)

**Goal**: A file moved or renamed in Git moves the same document in Outline, keeping its history, comments, stars and inbound links; `index.md` files become parent documents.

**Independent Test**: Rename a file that has a `resource` URL in a pull request merged to the branch, then verify that the same document (same identifier, same revisions and comments) is now at the new path, and no duplicate exists (spec.md US4).

### Tests for User Story 4

- [ ] T062 [P] [US4] Test rename and move handling in server/queues/tasks/GitSyncRunTask.test.ts (extend). Cover a moved file with `resource` keeping the document `id` and no new document, `index.md` becoming the parent of its folder's documents, and a non-matching `resource` creating a new document with front matter left unchanged

### Implementation for User Story 4

- [ ] T063 [US4] Detect renames and moves in the run task by matching removed and added paths that carry the same `resource` identifier, using the mapping resolver in server/utils/gitSync/mapping.ts (depends on T047, T044)
- [ ] T064 [US4] Move the matched document with the existing `documentMover` command in server/commands/documentMover.ts and update `data-model.md` `GitDocumentMapping.path`, so no new document is created and revisions, comments, stars and inbound links are kept (FR-018, SC-004, depends on T063)
- [ ] T065 [US4] Set the parent of documents in a folder to the document created from that folder's `index.md` in the run task and the first-import task, using `OKF` role detection from server/utils/gitSync/okf.ts (FR-017, depends on T017, T045)
- [ ] T066 [US4] Create a new document for a file whose `resource` matches no document in the linked collection, and leave that file's front matter as is (FR-019, spec.md US4 scenario 3, depends on T045)

**Checkpoint**: Renames and moves keep identity across both syncs

---

## Phase 7: User Story 5 - See where a collection is synced and why it failed (Priority: P2)

**Goal**: Every reader, including public share visitors, sees the "Synced with Git" badge; the sync panel shows recent runs, the webhook URL and the last redacted error. Readers cannot change the link.

**Independent Test**: Open a public share of a linked collection in a signed-out browser and verify the badge and sync panel are visible; force a failing sync and verify the last error shows the failing request and response with credentials removed (spec.md US5).

### Tests for User Story 5

- [ ] T067 [P] [US5] Test `gitLinks.info` and `gitLinks.runs` for readers, managers and non-readers in server/routes/api/gitLinks/gitLinks.test.ts (extend). Non-readers receive no information about the link (spec.md US5 scenario 3)
- [ ] T068 [P] [US5] Test that `shares.info` for a publicly shared collection includes only the badge fields and no token, secret or credential URL, in server/routes/api/shares/shares.test.ts (extend)
- [ ] T069 [P] [US5] Test that a forced sync failure stores a redacted `GitLink.lastError` with request and response, and logs contain the link identifier and provider but no credentials, in server/queues/tasks/GitSyncRunTask.test.ts (extend)

### Implementation for User Story 5

- [ ] T070 [US5] Implement `gitLinks.runs` with pagination (`limit` default 20, max 100, `cursor`) in server/routes/api/gitLinks/gitLinks.ts, returning redacted runs (contracts/git-links-api.md, FR-035, depends on T021)
- [ ] T071 [US5] Store the redacted `GitLink.lastError` shape `{ message, request?, response? }` on every failure in the run and first-import tasks, using server/utils/gitSync/redact.ts (FR-033, FR-037, depends on T015, T044, T030)
- [ ] T072 [US5] Add the badge fields to the `shares.info` response for publicly shared collections in server/routes/api/shares/shares.ts using `presentGitLinkBadge` (FR-032, FR-034, depends on T021)
- [ ] T073 [US5] Build the "Synced with Git" badge in app/scenes/Collection/components/GitSync/GitSyncBadge.tsx, with *Open in Git*, memoized and with stable props (AGENTS.md React rules, depends on T033)
- [ ] T074 [US5] Build the read-only sync panel in app/scenes/Collection/components/GitSync/GitSyncPanel.tsx showing recent runs, webhook URL, owner and last redacted error. Actions are shown only to managers (FR-033, depends on T033, T070)
- [ ] T075 [US5] Render the badge in the collection header in app/scenes/Collection/ and in the public share collection view in app/scenes/Shared/Collection.tsx, using `useLocationSelector` where the layout stays mounted (AGENTS.md React rules, depends on T072, T073)

**Checkpoint**: Readers and public share visitors see the badge and last error without being able to change the link

---

## Phase 8: User Story 6 - Authorship is recorded for Git and Outline changes (Priority: P2)

**Goal**: A Git change by a matching active workspace member is credited to that member; any other Git change is recorded as the link owner, labelled "via Git", with the commit author's name.

**Independent Test**: Push a commit from an author whose email matches a workspace member and one from an unknown email, then verify the revisions are credited accordingly (spec.md US6).

### Tests for User Story 6

- [ ] T076 [P] [US6] Test the authorship resolver in server/utils/gitSync/authorship.test.ts. Cover an exact case-insensitive match to an active member, no match, and a suspended member treated as unmatched (`data-model.md` `GitLink.ownerId` used as the fallback, spec.md US6 scenarios 1 to 3)
- [ ] T077 [P] [US6] Test that the run task records the revision author, `sourceMetadata.git` and the activity event data for an unmatched author in server/queues/tasks/GitSyncRunTask.test.ts (extend)

### Implementation for User Story 6

- [ ] T078 [US6] Implement the authorship resolver in server/utils/gitSync/authorship.ts. Look up an active, non-deleted user in `GitLink.teamId` whose email equals the commit author email ignoring case, returning the user or the owner with the author name (FR-024, research R11, SC-005)
- [ ] T079 [US6] Apply each inbound change in the run task with `createContext({ user })` for the matched member, or the link owner with `{ git: { via: "git", authorName } }` in `sourceMetadata` for unmatched authors (research R11, depends on T004, T045, T078)
- [ ] T080 [US6] Pass the `git` source metadata through `documentUpdater` into the revision and the activity event data (contracts/events.md, depends on T079)

**Checkpoint**: Git changes are attributed to members or labelled "via Git"

---

## Phase 9: User Story 7 - Conflicting edits are preserved, not overwritten (Priority: P2)

**Goal**: When a file changed in Git and Outline also has an unsynced edit, Outline keeps the Git file, commits its version as `<name>.outline-conflict.md`, and shows a notice that clears when the conflict copy is removed. Concurrent inbound and Outline edits are merged with three-way merge.

**Independent Test**: Change a file in Git and, before the sync completes, edit the same document in Outline; verify both versions exist in the repository and the notice appears on the document (spec.md US7).

### Tests for User Story 7

- [ ] T081 [P] [US7] Test the three-way merge in server/utils/gitSync/merge.test.ts. Cover a clean merge, a conflicting hunk that falls back to the Git version, and a missing base falling back to the conflict-copy path (research R8)
- [ ] T082 [P] [US7] Test conflict creation and clearing in server/queues/tasks/GitOutboundCommitTask.test.ts (extend) and server/queues/tasks/GitSyncRunTask.test.ts (extend). Cover the conflict copy committed beside an unchanged Git file, a `GitConflictCopy` row, and `resolvedAt` set when the conflict file is removed (FR-029, FR-030)

### Implementation for User Story 7

- [ ] T083 [US7] Implement the three-way merge in server/utils/gitSync/merge.ts using the `diff3` dependency from T001. The base is the file at `GitLink.lastSyncedCommit` read from the cache, "ours" is the Outline Markdown, and "theirs" is the Git Markdown (research R8, depends on T001, T019)
- [ ] T084 [US7] Use the merge in the run task: apply a clean merged result, and apply the Git version when hunks conflict, then mark the Outline version for the next outbound conflict copy (research R8, spec.md edge cases, depends on T083, T045)
- [ ] T085 [US7] Detect a file changed in Git since `GitLink.lastSyncedCommit` in the outbound task by comparing blobs at the last synced commit and the branch head, using `GitDocumentMapping.lastSyncedBlobOid` (spec.md assumptions, research R7, depends on T056)
- [ ] T086 [US7] Commit the Outline version as `<name>.outline-conflict.md` beside the unchanged Git file, creating a `GitConflictCopy` row with `data-model.md` `GitConflictCopy.conflictPath` and `data-model.md` `GitConflictCopy.documentId`, unique among unresolved rows (FR-029, data-model.md `data-model.md` `GitConflictCopy.conflictPath`, depends on T011, T085)
- [ ] T087 [US7] Set `data-model.md` `GitConflictCopy.resolvedAt` in the run task when the conflict file is removed from the repository, which clears the notice (FR-030, data-model.md `data-model.md` `GitConflictCopy.resolvedAt`, depends on T044, T086)
- [ ] T088 [US7] Expose `hasGitConflict` on the document presenter in server/presenters/document.ts, read from unresolved `GitConflictCopy` rows (data-model.md Changes to existing types)
- [ ] T089 [US7] Build the conflict notice on the document in app/scenes/Document/components/GitConflictNotice.tsx (added), with an accessible banner shown when `hasGitConflict` is set (FR-029, depends on T088)

**Checkpoint**: Conflicting edits are preserved and surfaced

---

## Phase 10: User Story 8 - Ownership and offboarding of a link (Priority: P3)

**Goal**: The owner is shown; any manager can change settings, take over, or unlink; unlinking stops syncing at once and keeps documents.

**Independent Test**: Suspend the owner, verify the link keeps syncing, take over as another manager, then unlink and verify that pushes and edits no longer sync while documents remain (spec.md US8).

### Tests for User Story 8

- [ ] T090 [P] [US8] Test the updater, takeover and deleter in server/commands/gitLinkUpdater.test.ts and server/commands/gitLinkDeleter.test.ts. Cover branch, folder, direction and token changes, token rotation to a new value, `accessToken` null clearing, takeover setting `data-model.md` `GitLink.ownerId`, and unlink setting `deletedAt`, cancelling queued runs and removing mappings
- [ ] T091 [P] [US8] Test the owner-inactive state and the update, takeover and delete routes in server/routes/api/gitLinks/gitLinks.test.ts (extend). Cover 403 for non-managers and the owner's suspended state shown in the presenter (FR-041)

### Implementation for User Story 8

- [ ] T092 [US8] Implement the updater in server/commands/gitLinkUpdater.ts for `data-model.md` `GitLink.branch`, `data-model.md` `GitLink.folder`, `data-model.md` `GitLink.direction` and `data-model.md` `GitLink.accessToken`, emitting `gitSync.updated` with changed field names only (contracts/git-links-api.md, FR-039, depends on T005, T008)
- [ ] T093 [US8] Implement the deleter in server/commands/gitLinkDeleter.ts. Set `deletedAt` on the link, mark queued `GitSyncRun` rows `canceled`, delete `GitDocumentMapping` rows, keep all documents, and emit `gitSync.deleted`. Pending outbound jobs become no-ops on fire (FR-039, spec.md US8 scenario 2, depends on T005, T009, T010)
- [ ] T094 [US8] Add the update, takeover and delete handlers in server/routes/api/gitLinks/gitLinks.ts. Return 403 when `TeamPreference.GitSync` is off for update, takeover and create, and 403 for non-managers (contracts/git-links-api.md, depends on T092, T093)
- [ ] T095 [US8] Implement the owner-inactive derivation in server/presenters/gitLink.ts from `owner.suspendedAt` or a missing team membership, shown in the panel (FR-041, spec.md US8 scenario 3, depends on T021)
- [ ] T096 [US8] Build the manager controls for edit, take over, rotate token and unlink in app/scenes/Collection/components/GitSync/GitSyncForm.tsx and GitSyncPanel.tsx, hidden for non-managers (FR-038, depends on T074, T092, T093, T094)
- [ ] T097 [US8] Implement the cache cleanup task in server/queues/tasks/GitCacheCleanupTask.ts that removes the bare cache directories of deleted links (plan.md project structure, research R10)

**Checkpoint**: Links can be owned, transferred and unlinked independently of people's account status

---

## Phase 11: User Story 9 - Workspace control of Git sync (Priority: P3)

**Goal**: A workspace admin can turn Git sync off or on for the whole workspace. Off refuses new links and ignores pushes and outbound commits; on resumes syncing.

**Independent Test**: Turn the setting off and verify that links cannot be created and that pushes to existing links are ignored; turn it on and verify syncing resumes (spec.md US9).

### Tests for User Story 9

- [ ] T098 [P] [US9] Test that each entry point checks `TeamPreference.GitSync`: create, update, test and takeover return 403 with a reason, the webhook returns 202 and logs a skipped run, and the run, outbound and first-import tasks do nothing, in server/routes/api/gitLinks/gitLinks.test.ts, server/routes/api/gitLinks/gitLinks.webhook.test.ts, server/queues/tasks/GitSyncRunTask.test.ts and server/queues/tasks/GitOutboundCommitTask.test.ts (extend)

### Implementation for User Story 9

- [ ] T099 [US9] Add the workspace switch "Git sync" to app/scenes/Settings/Security.tsx bound to `TeamPreference.GitSync` through the existing team preferences update (FR-001, FR-038, depends on T003)
- [ ] T100 [US9] Enforce the setting in the webhook handler, run task, outbound task and first-import task, so pushes are ignored and no commits are made while the setting is off (FR-002, contracts/git-webhook.md responses, depends on T041, T044, T056, T030)
- [ ] T101 [US9] Show the reason in the create form when the setting is off, in app/scenes/Collection/components/GitSync/GitSyncForm.tsx (spec.md US9 scenario 1, depends on T034, T099)

**Checkpoint**: All user stories are independently functional

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Security review items, end-to-end validation and quality gates

- [ ] T102 [P] Add a credential sweep test in server/queues/tasks/GitSyncRunTask.test.ts or a dedicated server/utils/gitSync/secrets.test.ts that uses a credential-bearing URL and a wrong token, then asserts no credential appears in API responses, errors, logs or events (SC-008, quickstart.md Scenario F)
- [ ] T103 [P] Add a test that a generic notification with a fabricated file list and content results in the repository's content, not the payload's (FR-012, quickstart.md Scenario F)
- [ ] T104 [P] Add tests for the private-address exception in server/utils/gitSync/http.test.ts: only `data-model.md` `GitLink.repositoryHost` reaches private addresses, `http:` is rejected unless `GIT_SYNC_ALLOW_INSECURE_HTTP`, and a cross-host redirect fails the run (FR-008, security review item 1)
- [ ] T105 Confirm the security review items in plan.md Security Review Requests (private-address limit, unsigned path, inactive-owner behaviour) against the implementation and record the results in the review notes, not as a new markdown file
- [ ] T106 Verify every constrained field in data-model.md has at least one implementing task citation, correcting any missing or unresolved citations in this file
- [ ] T107 Add JSDoc to every new exported function and class in server/ and app/ with lowercase `@param` and `@return` descriptions ending in a period (AGENTS.md documentation rules)
- [ ] T108 Run `yarn lint:changed`, `yarn tsc` and the targeted suites from quickstart.md section 2 (`yarn test server/utils/gitSync`, `yarn test server/routes/api/gitLinks`, and the others listed there), and fix failures
- [ ] T109 Verify live delivery to an open editor and the 15-second typical latency in a browser using the verify-outline skill (research R12, SC-001, quickstart.md Scenario B)
- [ ] T110 Run quickstart.md Scenarios A to F end to end, and record the outcomes in the completion report

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 onward)**: All depend on Foundational. US2 and US3 depend on US1's first import (mappings). US4 and US7 depend on US2's run task. US6 depends on US2
- **Polish (Final Phase)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent of other stories
- **US2 (P1)**: Needs the link and mappings from US1
- **US3 (P1)**: Needs mappings from US1 and the run task from US2 for push retries (T057)
- **US4 (P2)**: Needs the run task from US2
- **US5 (P2)**: Needs the link and run data from US1 and US2
- **US6 (P2)**: Needs the run task from US2
- **US7 (P2)**: Needs the run task (US2) and outbound task (US3)
- **US8 (P3)**: Needs the link model and runs
- **US9 (P3)**: Needs the entry points from US1 to US8

### Within Each User Story

- Tests alongside implementation, not as a test-first gate
- Models before services, services before endpoints, endpoints before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks marked [P] (T002 to T005) run in parallel
- Foundational models T009, T010, T011 and utilities T015, T016, T017 run in parallel after T008
- Story tests marked [P] run in parallel within each story

---

## Parallel Example: User Story 2

```bash
# Launch the story tests together:
Task: "Test the webhook route in server/routes/api/gitLinks/gitLinks.webhook.test.ts"
Task: "Test the run enqueuer in server/commands/gitSyncRunEnqueuer.test.ts"
Task: "Test the mapping resolver in server/utils/gitSync/mapping.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (includes spikes T006 and T007, which gate the design)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Link a test repository, test the connection, save, and confirm the first import
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational gives the foundation
2. US1 gives link and first import (MVP)
3. US2 adds inbound sync, US3 adds outbound sync (together they deliver the two P1 halves of the feature)
4. US4 to US7 add identity, visibility, authorship and conflicts (P2)
5. US8 and US9 add ownership and workspace control (P3)
6. Each story adds value without breaking earlier stories

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Spike results (T006, T007) are recorded in research.md, not in new documents
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
