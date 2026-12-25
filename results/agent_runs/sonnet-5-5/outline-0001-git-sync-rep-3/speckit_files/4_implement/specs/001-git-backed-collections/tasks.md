---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, webhook.md, okf-file.md), quickstart.md

**Tests**: The specification does not mandate a TDD approach, but plan.md (Testing) and AGENTS.md require collocated Vitest tests for utilities and business logic. Test tasks are therefore included for each story and are written before the implementation they cover. Server tests that use `vi.mock` or `vi.resetModules` MUST start with `// @vitest-isolate true`. Provider HTTP is mocked at the `server/utils/fetch.ts` boundary.

**Organization**: Tasks are grouped by user story. Stories are ordered by priority (P1: US1, US2; P2: US3, US4, US5, US7; P3: US6).

**Field citations**: Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraint lives only in data-model.md and is not repeated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US7)
- Every task names exact file paths

## Path Conventions

Monorepo web application (see plan.md Project Structure): plugin code in `plugins/git-sync/{shared,server,client}`, core models, migrations, policies and presenters in `server/`, client models and stores in `app/`. Tests are collocated as `*.test.ts` beside the file under test.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and shared types

- [X] T001 Create the plugin manifest in `plugins/git-sync/plugin.json` following the shape of `plugins/gitea/plugin.json`, and the empty directory layout from plan.md (`plugins/git-sync/{shared,server/{api,providers,lib,tasks,processors},client/components}`)
- [X] T002 [P] Define shared enums and summary types in `plugins/git-sync/shared/types.ts`: provider, direction, link state, paused reason, run direction and status (values per `data-model.md` `GitLink.provider`, `GitLink.direction`, `GitLink.state`, `GitLink.pausedReason`, `GitSyncRun.direction`, `GitSyncRun.status`), the reader summary and manager detail shapes from `contracts/api.md`, and the `GitCommitAuthor { name, email, verified }` value object
- [X] T003 [P] Add the optional `GIT_SYNC_BETA_TEAM_IDS` environment setting (comma list, optional) in `plugins/git-sync/server/env.ts`, following the plugin `env.ts` pattern used by `plugins/github/server/env.ts`
- [X] T004 Register the plugin skeleton (API router, tasks, processors placeholders) with `PluginManager` in `plugins/git-sync/server/index.ts`, following `plugins/gitea/server/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, policies, preferences, shared utilities and the provider interface. No user story can start before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Generate the migration with `yarn sequelize migration:create --name=create-git-sync` and implement `server/migrations/<timestamp>-create-git-sync.js` creating `git_links`, `git_sync_runs` and `git_file_mappings` with every column, enum, foreign key (cascade where noted), unique constraint and index listed in `data-model.md` for `GitLink.collectionId`, `GitLink.provider`, `GitLink.direction`, `GitLink.state`, `GitLink.pausedReason`, `GitLink.folder`, `GitSyncRun.gitLinkId`, `GitSyncRun.commitSha`, `GitSyncRun.status`, `GitSyncRun.skipped`, `GitFileMapping.documentId` and `GitFileMapping.path` (including the Indexes sections)
- [X] T006 Generate the migration with `yarn sequelize migration:create --name=add-revision-via-git` and implement `server/migrations/<timestamp>-add-revision-via-git.js` adding the nullable JSONB `viaGit` column to `revisions` (see "Changes to existing models" in `data-model.md`); use a non-blocking approach for the large `revisions` table
- [X] T007 [P] Implement the `GitLink` model in `server/models/GitLink.ts` with `@Encrypted` `token` and `webhookSecret` (`data-model.md` `GitLink.token`, `GitLink.webhookSecret`), associations to team, collection and owner (`data-model.md` `GitLink.ownerId`), validation of `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder` and `GitLink.direction`, and `assertOwnerActive()` (owner not suspended, not deleted, `can(owner, "update", collection)`); register it in `server/models/index.ts`
- [X] T008 [P] Implement the `GitSyncRun` model in `server/models/GitSyncRun.ts` for `data-model.md` `GitSyncRun.direction`, `GitSyncRun.status`, `GitSyncRun.commitSha`, `GitSyncRun.skipped`, `GitSyncRun.errorSummary` and `GitSyncRun.errorDetail`, with an `enqueuePending` helper that relies on the unique idempotency index and a scope returning oldest pending run per link; register it in `server/models/index.ts`
- [X] T009 [P] Implement the `GitFileMapping` model in `server/models/GitFileMapping.ts` for `data-model.md` `GitFileMapping.documentId`, `GitFileMapping.path`, `GitFileMapping.blobSha` and `GitFileMapping.conflictPath`; register it in `server/models/index.ts`
- [X] T010 [P] Add the nullable `viaGit` attribute (`{ name }`) to `server/models/Revision.ts` and to event `data` typing in `server/types.ts`
- [X] T011 Add the new event types `gitSync.link.created`, `gitSync.link.updated`, `gitSync.link.deleted` and `gitSync.run` (link, commit, files changed, duration) to `server/types.ts` (depends on T010)
- [X] T012 [P] Add `TeamPreference.GitSync` (boolean, default true) in `shared/types/team.ts` and its default in the team preference defaults used by `server/models/Team.ts`; expose the toggle in the workspace security or features settings in `app/scenes/Settings/` alongside similar preferences
- [X] T013 [P] Implement `GitSyncPolicy.isAvailable(team)` combining `TeamPreference.GitSync` and `GIT_SYNC_BETA_TEAM_IDS` in `plugins/git-sync/server/lib/availability.ts`
- [X] T014 [P] Implement `server/policies/gitLink.ts` (read: can read the collection; manage, takeover, delete: `manage` on the collection and Git sync available) and register it in `server/policies/index.ts`
- [X] T015 [P] Implement `redactGitSecrets` in `plugins/git-sync/server/lib/redact.ts` (tokens, URL basic-auth credentials, `Authorization` and `Private-Token` headers, the link's known secrets, body truncation to 8 KB) with tests in `plugins/git-sync/server/lib/redact.test.ts`
- [X] T016 [P] Implement folder and path normalization with escape checks in `plugins/git-sync/server/lib/paths.ts` (folder must stay under the repository per `data-model.md` `GitLink.folder`; image paths must stay under the repository; documents' paths under the folder) with tests in `plugins/git-sync/server/lib/paths.test.ts` covering `../` escapes
- [X] T017 [P] Define the `GitProvider` interface in `plugins/git-sync/server/providers/GitProvider.ts` (`getBranchHead`, `isCommitOnBranch`, `compare`, `listFiles`, `readFile`, `readBlob`, `writeFile`, `moveFile`, `deleteFile`, `getCommitAuthorVerification`, `testConnection`) per research R4, plus a provider factory keyed on `GitLink.provider` (`data-model.md`; `other` maps to the Gitea adapter)
- [X] T018 Implement the network pre-check in `plugins/git-sync/server/lib/hostCheck.ts`: require `https:` and use `server/utils/fetch.ts` DNS and redirect validation so a rejection becomes the message explaining the operator must permit the host (research R3); never pass `allowPrivateIPAddress`; with tests in `plugins/git-sync/server/lib/hostCheck.test.ts`
- [X] T019 [P] Write model tests in `server/models/GitLink.test.ts` (one link per collection per `data-model.md` `GitLink.collectionId`, secrets never in `toJSON`, `assertOwnerActive`) and `server/models/GitSyncRun.test.ts` (idempotent insert per `data-model.md` `GitSyncRun.commitSha`)
- [X] T020 [P] Add test factories `buildGitLink`, `buildGitSyncRun` and `buildGitFileMapping` in `server/test/factories.ts`

**Checkpoint**: Foundation ready; user stories can start.

---

## Phase 3: User Story 1 - Link a collection and import from Git (Priority: P1) 🎯 MVP

**Goal**: A manager links a collection, tests the connection and gets a first full import of the folder.

**Independent Test**: Link an empty collection to a repository folder with Markdown files in folders; verify documents, titles and nesting appear, a failing test connection shows redacted status code and body, and unauthorized or duplicate links are refused.

### Tests for User Story 1

- [X] T021 [P] [US1] OKF parser tests in `server/models/helpers/OKFHelper.test.ts` for front matter (`title`, `resource`), title fallbacks (first heading, file name) and malformed front matter, per `contracts/okf-file.md`
- [X] T022 [P] [US1] Provider adapter read-path tests with mocked `fetch` in `plugins/git-sync/server/providers/providers.test.ts` (`testConnection`, `listFiles`, `readFile`, `getBranchHead`, bounded response size) for GitHub, GitLab and Gitea
- [X] T023 [P] [US1] API tests in `plugins/git-sync/server/api/gitSync.test.ts` for `gitSync.create`, `gitSync.test`, `gitSync.info`, covering embedded credentials, non-HTTPS, unpermitted host, duplicate link (`409`), non-manager (`403`), workspace toggle off, and that responses never contain `token` or `webhookSecret`
- [X] T024 [P] [US1] First-import task tests in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts` for nesting from folders, `index.md` as parent, placeholder parent for folders without `index.md`, skipped files reported (malformed, oversized, non-Markdown)

### Implementation for User Story 1

- [X] T025 [US1] Add a front matter parser to `server/models/helpers/OKFHelper.ts` using `js-yaml` (returns `title`, `resource`, other fields, and body) per research R8
- [X] T026 [P] [US1] Implement `GitHubProvider` read operations in `plugins/git-sync/server/providers/GitHubProvider.ts` using `server/utils/fetch.ts`, bounded streaming reads (1 MB file limit) and rate-limit header handling
- [X] T027 [P] [US1] Implement `GitLabProvider` read operations in `plugins/git-sync/server/providers/GitLabProvider.ts` (same constraints as T026)
- [X] T028 [P] [US1] Implement `GiteaProvider` read operations (also serving `other`) in `plugins/git-sync/server/providers/GiteaProvider.ts` (same constraints as T026)
- [X] T029 [US1] Implement Zod schemas for create, update, test, info in `plugins/git-sync/server/api/schema.ts`, with fields constrained as in `data-model.md` `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder` (task-specific addition: default `docs` when omitted) and `GitLink.direction`
- [X] T030 [US1] Implement `gitSync.info`, `gitSync.create` and `gitSync.test` in `plugins/git-sync/server/api/gitSync.ts` per `contracts/api.md`: move embedded URL credentials into `GitLink.token`, generate `GitLink.webhookSecret` returned once, run `hostCheck`, authorize through `server/policies/gitLink.ts`, create the link in a transaction and enqueue the first reconcile run from `afterCommit` with non-fatal scheduling, emit `gitSync.link.created`; `test` returns redacted, size-limited `{ ok, status, body }` using T015
- [X] T031 [P] [US1] Implement `server/presenters/gitLink.ts` (reader summary and manager detail, never secrets) and `server/presenters/gitSyncRun.ts`, and add the `gitSync` summary to `server/presenters/collection.ts`
- [X] T032 [US1] Implement the reconcile path of `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`: under `MutexLock` keyed on the link, list files at the branch head, parse OKF, create documents with the existing document creation command with folder nesting and placeholder parents, record `GitFileMapping` rows (`data-model.md` `GitFileMapping.path`, `GitFileMapping.blobSha`), skip and report bad files in `GitSyncRun.skipped`, bounded concurrency of 4, 1 MB file limit, update link `lastSyncedCommit` and `lastSyncedAt`
- [X] T033 [US1] Register API, task and policy hooks for US1 in `plugins/git-sync/server/index.ts` and wire `gitSync.*` routes (depends on T030, T032)
- [X] T034 [P] [US1] Client models `app/models/GitLink.ts` and `app/models/GitSyncRun.ts` and store `app/stores/GitLinksStore.ts` (register in `app/stores/RootStore.ts`), using `CoalescedFetch` for fetch deduplication
- [X] T035 [US1] Build `plugins/git-sync/client/components/GitSyncSettingsDialog.tsx` (provider, URL, token, branch, folder, direction, Test connection result with status and body, webhook address and one-time secret display) and add the collection menu entry in `plugins/git-sync/client/index.tsx` (depends on T034)

**Checkpoint**: US1 delivers link, test and first import and is independently testable.

---

## Phase 4: User Story 2 - Pushes to Git update Outline (Priority: P1)

**Goal**: Verified pushes to the linked branch update, create, move and archive documents live, in order, without requiring an Outline account.

**Independent Test**: Send signed push notifications for a changed, added, renamed and removed file; verify update, creation, move, archive, ignore for other branches, and rejection of bad or missing signatures with identical responses.

### Tests for User Story 2

- [X] T036 [P] [US2] Webhook verifier tests in `plugins/git-sync/server/lib/GitWebhookVerifier.test.ts` for each provider scheme in `contracts/webhook.md`, constant-time compare, missing header on a provider link fails, generic hook needs bearer secret
- [X] T037 [P] [US2] Webhook route tests in `plugins/git-sync/server/api/webhook.test.ts`: identical `202` body for unknown link, toggle off, bad signature, other branch and duplicate; `413`/`415`/`429` cases; duplicate delivery creates one run
- [X] T038 [P] [US2] Inbound task tests added to `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: ordered per-link processing, commit not on branch is ignored or reconciled, truncated payload uses `compare`, removals archive (not delete), `resource` rename/move keeps the document, foreign or unknown `resource` creates a new document, duplicate `resource` reported, `.outline-conflict.md` files ignored, relative image escape rejected, absolute-URL images downloaded as attachments, nothing outside the linked collection touched

### Implementation for User Story 2

- [X] T039 [P] [US2] Add `compare`, `isCommitOnBranch` and commit-author verification reads to the three providers in `plugins/git-sync/server/providers/GitHubProvider.ts`, `GitLabProvider.ts` and `GiteaProvider.ts`
- [X] T040 [US2] Implement `GitWebhookVerifier` in `plugins/git-sync/server/lib/GitWebhookVerifier.ts` choosing the scheme from the stored `GitLink.provider` (never from request headers) using `crypto.timingSafeEqual`
- [X] T041 [US2] Implement `POST /api/gitSync.webhook/:linkId` in `plugins/git-sync/server/api/webhook.ts`: unauthenticated, raw body capped at 1 MB while reading, `RateLimiter` by IP and link id, identical `202 { success: true }` response paths, ignore branches other than the linked branch, create the pending `GitSyncRun` keyed on `after` (`data-model.md` `GitSyncRun.commitSha`, `GitSyncRun.beforeSha`) and enqueue `GitSyncInboundTask`; no-op when the workspace toggle is off
- [X] T042 [US2] Extend `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` with the ordered drain: take the oldest pending run per link under `MutexLock`, verify `after` is on the branch, derive changes from payload or `compare`, mark known Outline outbound commits `ignored`, re-enqueue while pending runs remain, retry transient failures with back-off honouring `Retry-After`, set link `error` state on persistent failures (research R6, R7, R17)
- [X] T043 [US2] Implement applying changes in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` (or a helper `plugins/git-sync/server/lib/applyInbound.ts`): update existing documents with `withTrailingNode` and `DocumentHelper.applyToState` inside a transaction holding a row lock for the whole save, create new documents, move with `documentMover`, archive with the existing archive path, authorize against the link owner and restrict to the linked collection (research R9; honour `resource` only per `contracts/okf-file.md`)
- [X] T044 [P] [US2] Implement image handling in `plugins/git-sync/server/lib/images.ts`: relative images read from the repository at the same commit through `paths.ts` checks, absolute URLs downloaded through the existing attachment download code subject to `server/utils/fetch.ts` filtering and size limits
- [X] T045 [US2] Update `GitFileMapping` (`data-model.md` `GitFileMapping.path`, `GitFileMapping.blobSha`, `GitFileMapping.documentId`) on each applied file, including moves, and record run results (`filesChanged`, `skipped`, durations) and emit `gitSync.run` events
- [X] T046 [US2] Register the webhook route and inbound task wiring in `plugins/git-sync/server/index.ts`

**Checkpoint**: US1 and US2 together give a working Git-to-Outline flow (MVP complete).

---

## Phase 5: User Story 3 - Edits in Outline are committed back to Git (Priority: P2)

**Goal**: Two-way links commit published edits, moves and deletions to Git with conflict protection; From Git only links are read-only.

**Independent Test**: Edit a published document in a two-way collection and see one commit after the quiet period with the correct author; change the file in Git concurrently and see the `.outline-conflict.md` copy and notice; confirm From Git only collections reject edits.

### Tests for User Story 3

- [X] T047 [P] [US3] Provider write-path tests in `plugins/git-sync/server/providers/providers.test.ts`: write, move, delete with author and committer, concurrency token conflicts (409/422) for all three providers
- [X] T048 [P] [US3] Outbound processor tests in `plugins/git-sync/server/processors/GitSyncOutboundProcessor.test.ts`: 60-second debounce coalesces edits, drafts are not committed, inbound links never commit, echo suppression of own commits
- [X] T049 [P] [US3] Outbound task tests in `plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts`: first commit writes `resource` front matter, moves move the file, deletes remove the file, conflict writes `<name>.outline-conflict.md` and sets `data-model.md` `GitFileMapping.conflictPath` without touching the Git file, later clean sync clears it
- [X] T050 [P] [US3] Policy tests in `server/policies/document.test.ts` for inbound-link read-only behaviour (denied for users, allowed for the sync actor)

### Implementation for User Story 3

- [X] T051 [P] [US3] Implement `writeFile`, `moveFile` and `deleteFile` as single commits with author and committer ("Outline", fixed no-reply address) and optimistic concurrency in `plugins/git-sync/server/providers/GitHubProvider.ts`, `GitLabProvider.ts` and `GiteaProvider.ts` (research R4, R12)
- [X] T052 [US3] Write an OKF serializer path in `server/models/helpers/OKFHelper.ts` (reuse `frontmatter`) that emits `type`, `title` and `resource` for a document, shared by the sync code
- [X] T053 [US3] Implement `GitSyncOutboundProcessor` in `plugins/git-sync/server/processors/GitSyncOutboundProcessor.ts` handling `documents.publish`, `documents.update`, `documents.move`, `documents.delete`, `documents.archive` (as applicable) with a per-document 60-second delayed event that aborts if the document changed since, following the `DebounceProcessor` pattern (research R6); skip drafts, inbound links, paused links and teams with Git sync off
- [X] T054 [US3] Implement `GitSyncOutboundTask` in `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts` executed under the same link `MutexLock`: send `GitFileMapping.blobSha` as the concurrency token, on conflict write `<name>.outline-conflict.md` and set `GitFileMapping.conflictPath`, record the resulting commit as an outbound `GitSyncRun` so the matching push is marked `ignored`, emit `gitSync.run`
- [X] T055 [US3] Enforce read-only documents for inbound links in `server/policies/document.ts` (deny update, delete, move and publish-style abilities except for the sync actor) and return the `403` message pointing to Git from document write endpoints in `server/routes/api/documents/documents.ts` (research R13)
- [X] T056 [P] [US3] Add `gitConflictPath` to `server/presenters/document.ts` when the mapping has a conflict, and build `plugins/git-sync/client/components/GitConflictNotice.tsx` shown on the document
- [X] T057 [P] [US3] Show the read-only banner linking to Git for inbound collections in `app/scenes/Collection/components/` and the document scene
- [X] T058 [US3] Register the outbound processor and task in `plugins/git-sync/server/index.ts`

**Checkpoint**: Two-way sync works with conflict protection.

---

## Phase 6: User Story 4 - Sync status and diagnostics (Priority: P2)

**Goal**: Readers see a sync badge and run history; managers see redacted request and response detail; public share visitors see a restricted view.

**Independent Test**: View a linked collection as reader, manager and share visitor after a failing sync and verify what each can see.

### Tests for User Story 4

- [X] T059 [P] [US4] API tests in `plugins/git-sync/server/api/gitSync.test.ts` for `gitSync.runs` (reader gets short summary only; manager gets `skipped` and redacted `errorDetail`), webhook address and owner restricted to managers
- [X] T060 [P] [US4] Share tests in `server/routes/api/shares/shares.test.ts`: `gitSync` is `{ linked: true }` by default and includes repository address, branch and open-in-Git URL only when `data-model.md` `GitLink.isPublicRepository` is true; no history, errors or hosts otherwise

### Implementation for User Story 4

- [X] T061 [US4] Implement `gitSync.runs` with pagination and role-dependent fields in `plugins/git-sync/server/api/gitSync.ts`, and `isPublicRepository` handling in `gitSync.update` (also needed by FR-022)
- [X] T062 [US4] Apply the public-share restriction to the `gitSync` object in `server/presenters/` and `server/routes/api/shares/shares.ts` per research R14
- [X] T063 [US4] Persist redacted, truncated `errorSummary` and `errorDetail` (`data-model.md` `GitSyncRun.errorSummary`, `GitSyncRun.errorDetail`) on failed runs in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` and `GitSyncOutboundTask.ts` using `redactGitSecrets`, and set `GitLink.lastError`
- [X] T064 [US4] Emit the `gitSync.runs.updated` WebSocket event to the collection room after each run: add handling in `server/queues/processors/WebsocketsProcessor.ts` and subscribe in `app/stores/GitLinksStore.ts` for live updates (FR-023)
- [X] T065 [P] [US4] Build `plugins/git-sync/client/components/GitSyncBadge.tsx` (repository, branch, commit, time, Open in Git; public share variant) and place it in `app/scenes/Collection/components/` and the shared collection view
- [X] T066 [P] [US4] Build `plugins/git-sync/client/components/GitSyncPanel.tsx` (run history, last error, manager-only request/response detail, webhook address, owner, public-repository toggle)

**Checkpoint**: Status and diagnostics work for all audiences.

---

## Phase 7: User Story 5 - Correct authorship in both directions (Priority: P2)

**Goal**: Commit authors are attributed to verified workspace members, otherwise to the owner labelled *via Git*; attribution never widens permissions.

**Independent Test**: Push commits by a matching verified member, a non-member and a member's unverified email; verify revision author and *via Git* label in each case.

### Tests for User Story 5

- [X] T067 [P] [US5] Attribution tests in `plugins/git-sync/server/lib/attribution.test.ts`: exact case-insensitive match within the team, verified versus unverified, generic hooks never verified, non-member becomes owner plus `viaGit`, authorization always evaluated against the owner

### Implementation for User Story 5

- [X] T068 [US5] Implement `plugins/git-sync/server/lib/attribution.ts` resolving a `GitCommitAuthor` to a member or a *via Git* marker per research R10 (provider verification or authenticated pusher email equality)
- [X] T069 [US5] Use attribution in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` when saving: set revision author and `lastModifiedById` to the matched member or owner, persist `viaGit` on the revision and event data, and store an attribution summary in `GitSyncRun.attribution`; keep permission checks on the owner
- [X] T070 [P] [US5] Present `viaGit` in `server/presenters/revision.ts` and `server/presenters/event.ts`, and show the *via Git* label in history and activity UI in `app/components/` (revision list item and event item components)

**Checkpoint**: Authorship is correct in both systems.

---

## Phase 8: User Story 7 - Self-hosted Git on private networks (Priority: P2)

**Goal**: Operator-permitted private hosts work; unpermitted internal addresses, redirects and image URLs are refused with a clear explanation.

**Independent Test**: Link a host on `ALLOWED_PRIVATE_IP_ADDRESSES` (works), one not on it (refused with operator message), one that redirects to an internal address (refused), and an `http://` URL (refused).

### Tests for User Story 7

- [X] T071 [P] [US7] Private-network tests in `plugins/git-sync/server/lib/hostCheck.test.ts` and `plugins/git-sync/server/providers/providers.test.ts`: permitted private host succeeds; unpermitted refused with operator message; redirect to internal address refused; DNS resolving to internal address refused; `http://` refused; image URL pointing at an internal host refused

### Implementation for User Story 7

- [X] T072 [US7] Verify and fix every outbound call path in `plugins/git-sync/server/providers/*.ts` and `plugins/git-sync/server/lib/images.ts` so all use `server/utils/fetch.ts` with redirect and DNS validation and none pass `allowPrivateIPAddress`; surface the operator message from `hostCheck` in `gitSync.create`, `gitSync.update` and `gitSync.test`
- [X] T073 [US7] Display the "operator must permit this host" error clearly in `plugins/git-sync/client/components/GitSyncSettingsDialog.tsx`

**Checkpoint**: Private-network scenarios behave per FR-009 with no per-link bypass.

---

## Phase 9: User Story 6 - Link ownership, offboarding and take over (Priority: P3)

**Goal**: Owner suspension, removal or loss of access pauses the link; managers can take over, rotate secrets, edit settings and unlink.

**Independent Test**: Suspend the owner and verify the link pauses with a visible reason and nothing is applied in their name; take over with a new token and verify catch-up from the branch head; unlink and verify secrets are gone and documents remain.

### Tests for User Story 6

- [X] T074 [P] [US6] Owner lifecycle tests in `plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts`: suspended, deleted, demoted owner pauses the link within the processor run with the right `data-model.md` `GitLink.pausedReason`; inbound runs stay `pending`; nothing applied under that identity
- [X] T075 [P] [US6] API tests in `plugins/git-sync/server/api/gitSync.test.ts` for `gitSync.update`, `gitSync.takeover` (`400` unless paused; clears the former token; requires new token; enqueues reconcile), `gitSync.rotateSecret`, `gitSync.delete` (idempotent; secrets and mappings removed; documents kept), and branch or folder change enqueuing reconcile

### Implementation for User Story 6

- [X] T076 [US6] Implement `gitSync.update`, `gitSync.takeover`, `gitSync.rotateSecret` and `gitSync.delete` in `plugins/git-sync/server/api/gitSync.ts` per `contracts/api.md` (state transitions per `data-model.md` `GitLink.state`; secrets per `data-model.md` `GitLink.token` and `GitLink.webhookSecret`; emit `gitSync.link.updated` and `gitSync.link.deleted`; delete cascades runs and mappings, stopping webhooks and outbound immediately)
- [X] T077 [US6] Call `GitLink.assertOwnerActive()` at the start of `GitSyncInboundTask` and `GitSyncOutboundTask`, pausing the link with a reason, leaving inbound runs `pending` and applying nothing (research R11)
- [X] T078 [US6] Implement `GitSyncOwnerProcessor` in `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts` pausing links on `users.suspend`, `users.delete` and `users.demote` (existing `UserSuspendedProcessor`, `UserDeletedProcessor`, `UserDemotedProcessor` as reference) and register it in `plugins/git-sync/server/index.ts`
- [X] T079 [P] [US6] Add owner-paused state, reason and **Take over** (token prompt), rotate secret and unlink actions to `plugins/git-sync/client/components/GitSyncPanel.tsx` and `GitSyncSettingsDialog.tsx`; update `app/stores/GitLinksStore.ts` actions

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, cleanup, hardening and validation

- [X] T080 [P] Implement `CleanupGitSyncRunsTask` in `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts` keeping the newest 200 runs per link (`data-model.md` `GitSyncRun`, Indexes), register it as a periodic task, with a test
- [X] T081 [P] Emit metrics `git_sync.linked_collections`, `git_sync.commits_total{direction}`, `git_sync.push_latency_ms` (`finishedAt - receivedAt`) and `git_sync.conflicts_total` via the repository's existing metrics/Logger facility in the inbound and outbound tasks (research R18, FR-031)
- [X] T082 [P] Ensure error logging includes link id, provider and the redacted failing request (FR-030) and verify `Logger` sanitization covers git secrets; add a test asserting no secret appears in logs, events or run history in `plugins/git-sync/server/lib/redact.test.ts`
- [X] T083 [P] Add a security regression test in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts` that a push cannot modify documents outside the linked collection or workspace (SC-008)
- [X] T084 Handle edge cases from spec.md: branch or repository deleted or renamed sets `error` state without removing content; force-push reconciles to head; pushes of thousands of files continue in 5,000-file chunks of the same run; add tests in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`
- [X] T085 Run `yarn db:migrate`, `yarn test plugins/git-sync`, `yarn test server/models/GitLink.test.ts`, `yarn test server/policies/document.test.ts`, `yarn tsc`, `yarn lint` and `yarn format`; fix any failures
- [X] T086 Walk through the scenarios in `specs/001-git-backed-collections/quickstart.md` (optionally using the `verify-outline` skill) and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories.
- **User Stories (Phases 3-9)**: All depend on Foundational. US1 then US2 form the MVP; US3 to US7 build on the shared tasks and API files.
- **Polish (Phase 10)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: After Foundational. Provides providers (read), API skeleton, first import and settings dialog.
- **US2 (P1)**: After Foundational; reuses US1 provider adapters and `GitSyncInboundTask` (T032), so schedule after US1 in a single-developer flow.
- **US3 (P2)**: After US1 and US2 (shares providers, mappings and the link lock).
- **US4 (P2)**: After US1 (API and presenters); error detail persistence (T063) touches US2/US3 tasks.
- **US5 (P2)**: After US2 (hooks into inbound apply).
- **US7 (P2)**: After US1; mostly verification across US1 to US3 code paths.
- **US6 (P3)**: After US1 and US2; `assertOwnerActive` (T077) touches the outbound task from US3.

### Within Each Story

- Tests first (expected to fail), then models/helpers, providers, tasks, API, then UI.
- Tasks editing the same file (`gitSync.ts`, `GitSyncInboundTask.ts`, provider files) are sequential.

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T007 to T010, T012 to T017, T019 and T020 after their dependencies.
- US1: tests T021 to T024; providers T026 to T028; T031 and T034.
- US2: tests T036 to T038; T039 and T044.
- US3: tests T047 to T050; T051, T056 and T057.
- US4: T059, T060, T065 and T066.
- Different stories can be built in parallel by different developers once US1 and US2 core files exist.

### Parallel Example: User Story 1

```text
Task: "Provider read operations in plugins/git-sync/server/providers/GitHubProvider.ts"  (T026)
Task: "Provider read operations in plugins/git-sync/server/providers/GitLabProvider.ts"  (T027)
Task: "Provider read operations in plugins/git-sync/server/providers/GiteaProvider.ts"   (T028)
Task: "Client models and store in app/models/GitLink.ts and app/stores/GitLinksStore.ts"  (T034)
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete US1 (link, test, first import) and validate.
3. Complete US2 (webhook, ordered inbound sync) and validate: this is the MVP ("runbooks from Git are visible and stay current in Outline").

### Incremental Delivery

1. Add US3 (outbound commits, conflicts, read-only inbound links).
2. Add US4 (status and diagnostics) and US5 (authorship).
3. Add US7 (private-network verification) before enabling for design partners that use private hosts.
4. Add US6 (ownership and offboarding) before wider rollout; it is required for safe offboarding.
5. Finish with Polish and the quickstart validation, keeping `GIT_SYNC_BETA_TEAM_IDS` set during beta.

### Notes

- Do not add translation strings manually; do not create new Markdown files other than Spec Kit documents.
- Commit after each task or logical group; stop at any checkpoint to validate a story.
