---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, webhook.md, okf-file.md), quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md (Automated checks) call for collocated Vitest files, and the feature is security-sensitive (FR-007, FR-008, FR-014, SC-005). Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`. Do not create new test directories.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US7)
- Paths are relative to the repository root. `data-model.md` means `specs/001-git-backed-collections/data-model.md`.

## Path Conventions

Monorepo plugin per plan.md: `plugins/gitsync/{shared,server,client}`, plus core touches in `server/models`, `server/migrations`, `server/policies`, `server/presenters`, `shared/types.ts`, `app/stores`, `app/models`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin scaffold and shared types

- [X] T001 Create plugin manifest `plugins/gitsync/plugin.json` (id `gitsync`, name, description) following `plugins/gitea/plugin.json`
- [X] T002 [P] Define `GitProvider` (`github|gitlab|gitea|other`), `GitDirection` (`two_way|from_git`), `GitLinkStatus` (`active|paused|owner_unavailable|error`), `GitSyncRunTrigger`, `GitSyncRunStatus` enums in `plugins/gitsync/shared/types.ts`, matching `data-model.md` GitLink.provider, GitLink.direction, GitLink.status, GitSyncRun.trigger, GitSyncRun.direction and GitSyncRun.status
- [X] T003 [P] Add `TeamPreference.GitSyncEnabled` and `TeamPreference.GitSyncApprovedHosts` (types, defaults: enabled true, hosts empty array) and event names `gitSync.created|updated|deleted|run` to `shared/types.ts`, citing `data-model.md` Team preferences `gitSyncEnabled` and `gitSyncApprovedHosts`
- [X] T004 [P] Add beta feature-flag check helper in `plugins/gitsync/server/env.ts` (no server-wide config required; flag only gates registration and the 404-equivalent responses per contracts/api.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, security primitives and provider abstraction required by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create migration `server/migrations/<timestamp>-create-git-sync.js` (generate with `yarn sequelize migration:create --name=create-git-sync`) creating `git_links`, `git_sync_runs`, `git_document_syncs` with the fields, enums, FKs, indexes and uniques in `data-model.md` (GitLink.collectionId unique with cascade, GitSyncRun `(linkId, afterSha, trigger, direction)` unique, GitDocumentSync `(linkId, documentId)` and `(linkId, path)` unique, `(linkId, createdAt)` index)
- [X] T006 [P] Create `server/models/GitLink.ts` with `@Encrypted` columns for `GitLink.accessToken` and `GitLink.webhookSecret` (never serialised), and fields/validation per `data-model.md` GitLink.repositoryUrl (HTTPS only, credentials stripped), GitLink.folder (normalised, default `docs/`), GitLink.branch, GitLink.lastSyncedSha, GitLink.lastSyncedAt, GitLink.lastError
- [X] T007 [P] Create `server/models/GitSyncRun.ts` per `data-model.md` GitSyncRun.beforeSha, GitSyncRun.afterSha, GitSyncRun.filesChanged, GitSyncRun.durationMs, GitSyncRun.errors, GitSyncRun.payload (normalised changes only, never headers/secrets)
- [X] T008 [P] Create `server/models/GitDocumentSync.ts` per `data-model.md` GitDocumentSync.documentId, GitDocumentSync.path, GitDocumentSync.lastBlobSha, GitDocumentSync.lastContentHash, GitDocumentSync.conflictPath, GitDocumentSync.lastOutboundCommitSha
- [X] T009 Register the three models and associations (Collection hasOne GitLink, GitLink hasMany runs and document syncs) in `server/models/index.ts`; add model tests for secret non-serialisation in `server/models/GitLink.test.ts`
- [X] T010 [P] Add test factories `buildGitLink`, `buildGitSyncRun` to `server/test/factories.ts`
- [X] T011 [P] Implement `plugins/gitsync/server/lib/GitPaths.ts` (normalise, confine to `GitLink.folder`, reject `..`, absolute paths, backslashes, NULs, image-extension check) with tests in `plugins/gitsync/server/lib/GitPaths.test.ts` (contracts/okf-file.md Paths)
- [X] T012 [P] Implement `plugins/gitsync/server/lib/Redaction.ts` (strip `user:token@` from URLs, errors, excerpts, request/response detail; size-limited excerpt) with tests in `plugins/gitsync/server/lib/Redaction.test.ts` (FR-002, SC-005)
- [X] T013 [P] Implement `plugins/gitsync/server/lib/OKFFile.ts` (parse with `js-yaml` safe schema and serialise via `OKFHelper`; `title`, `resource`; reject malformed front matter and non-UTF-8; outbound writes front matter and body only) with tests in `plugins/gitsync/server/lib/OKFFile.test.ts` (contracts/okf-file.md)
- [X] T014 Implement `plugins/gitsync/server/lib/GitFetch.ts` wrapping `server/utils/fetch.ts`: single host from the link URL, manual redirects with same-host-only follow, loopback/link-local/metadata always refused, private ranges allowed only via `ALLOWED_PRIVATE_IP_ADDRESSES` or the `Team.preferences.gitSyncApprovedHosts` entry, re-validation of resolved addresses per request, streaming size caps; tests in `plugins/gitsync/server/lib/GitFetch.test.ts` (FR-004, R4)
- [X] T015 Implement abstract `plugins/gitsync/server/providers/GitProvider.ts` (authenticate webhook, parse push payload, compare commits, list/read files and blobs at a commit, commit file with author/committer, test connection) and a provider factory keyed by `GitLink.provider`
- [X] T016 [P] Implement `plugins/gitsync/server/providers/GitHubProvider.ts` (`X-Hub-Signature-256` HMAC check via `safeEqual` from `server/utils/crypto.ts`, contents/trees/commits API) with `GitHubProvider.test.ts`
- [X] T017 [P] Implement `plugins/gitsync/server/providers/GitLabProvider.ts` (`X-Gitlab-Token` constant-time check, repository files/commits API) with `GitLabProvider.test.ts`
- [X] T018 [P] Implement `plugins/gitsync/server/providers/GiteaProvider.ts` (`X-Gitea-Signature` HMAC check, contents API) with `GiteaProvider.test.ts`
- [X] T019 [P] Implement `plugins/gitsync/server/providers/GenericProvider.ts` (`Authorization: Bearer <secret>` constant-time check, Gitea/GitHub-compatible contents API; Test connection reports unsupported servers) with `GenericProvider.test.ts`
- [X] T020 [P] Create policy `server/policies/gitLink.ts` (manage actions require collection `update` plus Manage; read allowed to anyone who can read the collection) and register it in `server/policies/index.ts`; tests in `server/policies/gitLink.test.ts`
- [X] T021 [P] Create presenter `server/presenters/gitLink.ts` with a public summary (provider, credential-free `GitLink.repositoryUrl`, branch, lastSyncedSha, lastSyncedAt, status ok|paused|failed) and a manager view that omits `GitLink.accessToken` and `GitLink.webhookSecret`; register in `server/presenters/index.ts`; tests in `server/presenters/gitLink.test.ts`
- [X] T022 [P] Create zod schemas for all `gitLinks.*` and `gitSync.*` endpoints in `plugins/gitsync/server/api/schema.ts` per contracts/api.md
- [X] T023 Create `plugins/gitsync/server/index.ts` registering `PluginManager.add` for `Hook.API`, `Hook.Task` and `Hook.Processor` (initially with empty arrays filled in by story phases), gated by the T004 flag

**Checkpoint**: Foundation ready; user story implementation can begin.

---

## Phase 3: User Story 1 - Link a collection and get a first import (Priority: P1) 🎯 MVP

**Goal**: A manager links a collection, tests the connection and gets a first full import with nesting from folder structure.

**Independent Test**: Link a collection to a test repository (mocked provider API) and confirm Markdown files appear as nested documents, with `index.md` as the parent and credentials never exposed.

### Tests for User Story 1

- [X] T024 [P] [US1] API tests for `gitLinks.create`, `gitLinks.info`, `gitLinks.test` and `gitLinks.webhookInfo` (embedded `user:token@` stripped, webhook secret returned once, test excerpt sanitised, non-manager refused, private host unapproved refused) in `plugins/gitsync/server/api/gitLinks.test.ts`
- [X] T025 [P] [US1] Tests for first import (nesting, `index.md` parent, malformed file skipped with per-file error, 500-file batching, never deletes) in `plugins/gitsync/server/tasks/GitSyncFullImportTask.test.ts`

### Implementation for User Story 1

- [X] T026 [US1] Implement `plugins/gitsync/server/commands/gitLinkCreator.ts` (strip and store embedded credential per FR-002, generate webhook secret, validate overlapping two-way folders per `data-model.md` GitLink.folder validation, set owner, transaction, emit `gitSync.created`, schedule full import in `afterCommit` non-fatally)
- [X] T027 [US1] Implement `plugins/gitsync/server/commands/gitSyncApplier.ts` create/update path: apply parsed OKF files through `documentCreator`/`documentUpdater` always with the link's `collectionId`, nesting from folders and `index.md` parents, writing `GitDocumentSync` rows (path, blob sha, content hash) (FR-012, FR-014, R7)
- [X] T028 [US1] Implement `plugins/gitsync/server/tasks/GitSyncFullImportTask.ts` (batched list/read at the branch head, uses applier, creates `GitSyncRun` with trigger `link`, records per-file errors, advances `GitLink.lastSyncedSha` only on success, emits `gitSync.run`)
- [X] T029 [US1] Implement `gitLinks.create`, `gitLinks.info`, `gitLinks.test`, `gitLinks.webhookInfo` (rate limited) in `plugins/gitsync/server/api/gitLinks.ts` using schemas, policy and presenter (thin routes, `AuthenticationType.APP` for credential-changing routes, use the loaded collection's canonical `id`)
- [X] T030 [P] [US1] Create client model `app/models/GitLink.ts` and store `app/stores/GitLinksStore.ts` (register in `app/stores/RootStore.ts`; use `CoalescedFetch` for fetches)
- [X] T031 [US1] Create `plugins/gitsync/client/components/GitLinkForm.tsx` (provider, URL, write-only token, branch, folder default `docs/`, direction, Test connection result with status and excerpt) and mount a Git tab in Collection settings in the collection scene under `app/scenes/Collection/`
- [X] T032 [US1] Create manager-only `plugins/gitsync/client/components/GitSyncPanel.tsx` (webhook URL and secret via `gitLinks.webhookInfo`, owner, last first-import run progress)
- [X] T033 [US1] Wire API, tasks and client registration for US1 in `plugins/gitsync/server/index.ts` and `plugins/gitsync/client/index.tsx`

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Pushes to Git update Outline (Priority: P1)

**Goal**: Authenticated pushes to the linked branch add, modify, move and archive documents in order and idempotently.

**Independent Test**: Send signed push payloads (add, modify, remove, rename with `resource`, other branch, bad signature) and verify the documents.

### Tests for User Story 2

- [X] T034 [P] [US2] Webhook tests per provider (valid/invalid auth, uniform `401 {"ok":false}` for unknown/disabled/deleted link, wrong-mechanism headers rejected, other branch `202 ignored`, 1 MB cap, rate limit, redelivery idempotent) in `plugins/gitsync/server/api/webhook.test.ts`
- [X] T035 [P] [US2] Inbound task tests (add/modify/remove archives, ordered per link, idempotent by `GitSyncRun.afterSha`, force-push fallback to full resync, paths outside folder dropped, `resource` outside collection treated as new, duplicate `resource` first path wins, relative image read at commit, absolute image copied as attachment, echo commit skipped) in `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts`
- [X] T036 [P] [US2] Applier confinement tests (never touches documents outside the linked collection regardless of owner permissions) in `plugins/gitsync/server/commands/gitSyncApplier.test.ts`

### Implementation for User Story 2

- [X] T037 [US2] Implement `plugins/gitsync/server/api/webhook.ts` (`POST /gitsync.webhook/:linkId`; raw body capture with streaming 1 MB cap; stored `GitLink.provider` alone chooses the mechanism; dummy HMAC for unknown ids; per-IP and per-link `RateLimiter`; insert `GitSyncRun` unique on `GitSyncRun.afterSha`, enqueue in `afterCommit`; ignore other refs; generic `{ref,before,after}` diffed via provider compare) per contracts/webhook.md
- [X] T038 [US2] Implement `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` (per-link ordering lock via `Redis.ephemeralClient`, orders by run `createdAt`, fetches added/modified files at `GitSyncRun.afterSha`, normalises paths with `GitPaths`, missing `GitSyncRun.beforeSha` triggers full resync, advances `GitLink.lastSyncedSha` only on success, per-file errors, `gitSync.run` event)
- [X] T039 [US2] Extend `plugins/gitsync/server/commands/gitSyncApplier.ts` with `resource` matching restricted to the linked collection (update in place and move via `documentMover`), archive on removal, duplicate-`resource` handling, per-`GitDocumentSync.path` rename tracking (FR-013, SC-007)
- [X] T040 [US2] Implement image handling in `plugins/gitsync/server/commands/gitSyncApplier.ts`: relative images read from the repository at the same commit (inside repo, image types only), absolute URLs copied as attachments through the standard guarded download path (FR-015)
- [X] T041 [US2] Register webhook route and `GitSyncInboundTask` in `plugins/gitsync/server/index.ts`; add editor-visible notice for `from_git` links on documents (Assumptions, open question 1) in `plugins/gitsync/client/components/GitSyncBadge.tsx` or the document header component under `app/scenes/Document/`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Outline edits are committed back to Git (Priority: P2)

**Goal**: Two-way links commit edits, moves and new documents as OKF files, debounced, conflict-safe, without echo loops.

**Independent Test**: Edit and publish a document in a two-way linked collection and verify one commit with the right author and content; verify conflict copy and no commits for `from_git`.

### Tests for User Story 3

- [X] T042 [P] [US3] Outbound task tests (one commit for several edits within 60 s, author = editor and committer = "Outline", `resource` added on first commit, move moves file, drafts excluded, no permissions/comments in output, `from_git` commits nothing, rejected commit recorded without retry loop, conflict writes `<name>.outline-conflict.md`) in `plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts`
- [X] T043 [P] [US3] Processor tests (event to debounced job coalescing per document, only linked collection, two-way only) in `plugins/gitsync/server/processors/GitSyncOutboundProcessor.test.ts`

### Implementation for User Story 3

- [X] T044 [US3] Implement `plugins/gitsync/server/processors/GitSyncOutboundProcessor.ts` for `documents.publish`, `documents.update`, `documents.move`, `documents.title_change` (Redis debounce key 60 s, job id per document, skip drafts and non-two-way links) (R9)
- [X] T045 [US3] Implement `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts` (re-read latest content, compare `GitDocumentSync.lastBlobSha` with the remote blob, conflict copy and conflict notice flag via `GitDocumentSync.conflictPath`, commit through provider with author=editor, record `GitDocumentSync.lastOutboundCommitSha`, set error state on rejected commit, `gitSync.run` event)
- [X] T046 [US3] Add echo-loop guard in `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` skipping pushes whose `GitSyncRun.afterSha` or commits match a recorded `GitDocumentSync.lastOutboundCommitSha`
- [X] T047 [US3] Add conflict notice to the document view in `plugins/gitsync/client/components/GitConflictNotice.tsx` shown when `GitDocumentSync.conflictPath` is set (expose via document presenter in `server/presenters/document.ts` without internal fields)
- [X] T048 [US3] Register processor and task in `plugins/gitsync/server/index.ts`

**Checkpoint**: US1 to US3 work independently.

---

## Phase 6: User Story 4 - Authorship and history are accurate (Priority: P2)

**Goal**: Git changes are credited to the matching workspace member or to the link owner labelled *via Git*, without granting permissions.

**Independent Test**: Push commits from a matching and a non-matching author and inspect revisions and activity.

### Tests for User Story 4

- [X] T049 [P] [US4] Tests for `AuthorResolver` (exact case-insensitive match of verified/primary emails only, inactive members ignored, Viewer match yields *via Git* attribution, provider-verified pusher email preferred) in `plugins/gitsync/server/lib/AuthorResolver.test.ts`

### Implementation for User Story 4

- [X] T050 [US4] Implement `plugins/gitsync/server/lib/AuthorResolver.ts` per R8 and FR-016
- [X] T051 [US4] Use `AuthorResolver` in `plugins/gitsync/server/commands/gitSyncApplier.ts` to set revision author and `lastModifiedById`, store `gitAuthor` name metadata on the revision/event, and keep the applier permission-independent of the matched user
- [X] T052 [US4] Show "via Git" label with the author's name in revision and activity UI under `app/components/` (history list) using the revision metadata from T051

**Checkpoint**: Attribution correct for matching and non-matching authors.

---

## Phase 7: User Story 5 - Readers see sync status (Priority: P2)

**Goal**: Everyone who can see the collection (including public share visitors) sees a badge with non-secret details; managers get the panel with redacted error detail.

**Independent Test**: View a linked collection as a member, a public share visitor and a manager.

### Tests for User Story 5

- [X] T053 [P] [US5] Tests that collection and share presenters include only the public `gitSync` summary, and that `gitLinks.info` and `gitLinks.runs` hide webhook URL/secret, token, `GitLink.lastError` and run errors from non-managers, in `server/presenters/collection.test.ts` and `plugins/gitsync/server/api/gitLinks.test.ts`

### Implementation for User Story 5

- [X] T054 [US5] Add the public `gitSync` summary object to the collection and share presenters in `server/presenters/collection.ts` and `server/presenters/share.ts` (R12), and ensure public share queries load the link
- [X] T055 [US5] Implement `gitLinks.runs` (paginated, redacted errors, managers only) in `plugins/gitsync/server/api/gitLinks.ts` and add manager-only `GitLink.lastError` (request method, credential-free URL, status, sanitised excerpt) to the `gitLinks.info` manager view
- [X] T056 [P] [US5] Create `plugins/gitsync/client/components/GitSyncBadge.tsx` ("Synced with Git", credential-free URL, branch, last commit and time, *Open in Git* link, paused/failed state) and render it in the collection scene and the shared collection view under `app/scenes/Collection/` and `app/scenes/Shared/`
- [X] T057 [US5] Extend `plugins/gitsync/client/components/GitSyncPanel.tsx` with recent runs and redacted last error detail; readers see only a generic "last sync failed" state

**Checkpoint**: Visibility rules satisfied for readers, share visitors and managers.

---

## Phase 8: User Story 6 - Link ownership and offboarding (Priority: P2)

**Goal**: Managers can edit, rotate, take over and unlink; an unavailable owner pauses syncing until take-over.

**Independent Test**: Suspend the owner, push (held), take over, and confirm held pushes apply in order.

### Tests for User Story 6

- [X] T058 [P] [US6] Tests for `gitLinks.update` (branch/folder change queues resync, never deletes documents, direction change), `gitLinks.rotate`, `gitLinks.takeover` (requires new token or `reuseToken`, emits `gitSync.updated` with `takeover`), `gitLinks.delete` (stops immediately, keeps documents) and loss-of-Manage refusal, in `plugins/gitsync/server/api/gitLinks.test.ts`
- [X] T059 [P] [US6] Tests for `GitSyncOwnerProcessor` and held-run replay (owner suspended/deleted sets `owner_unavailable`, inbound runs `held`, outbound paused, replay in order after take-over, collection delete/archive discards secrets and stops syncing) in `plugins/gitsync/server/processors/GitSyncOwnerProcessor.test.ts`

### Implementation for User Story 6

- [X] T060 [US6] Implement `gitLinks.update`, `gitLinks.rotate` and `gitLinks.delete` in `plugins/gitsync/server/api/gitLinks.ts` (`gitSync.updated` events with changed-field names and flags only, never values; resync run on branch/folder change)
- [X] T061 [US6] Implement `plugins/gitsync/server/commands/gitLinkTakeover.ts` and `gitLinks.takeover` (token confirmation required, ownership change, event, re-queue held runs in order, status back to `active`)
- [X] T062 [US6] Implement `plugins/gitsync/server/processors/GitSyncOwnerProcessor.ts` for `users.suspend`, `users.delete`, `collections.delete`, `collections.archive`; set `GitLink.status` to `owner_unavailable` or delete the link and discard secrets, with manager notice
- [X] T063 [US6] Make `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` and `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts` store `held` runs and skip work when the link owner is unavailable
- [X] T064 [US6] Add edit, rotate token, take over and unlink actions plus the "Owner unavailable — take over to resume" notice to `plugins/gitsync/client/components/GitSyncPanel.tsx` and `GitLinkForm.tsx`
- [X] T065 [US6] Register `GitSyncOwnerProcessor` in `plugins/gitsync/server/index.ts`

**Checkpoint**: Offboarding is safe and recoverable.

---

## Phase 9: User Story 7 - Workspace admin control (Priority: P3)

**Goal**: Admins toggle Git sync workspace-wide and approve private hosts without operator changes.

**Independent Test**: Toggle the setting and verify webhooks and outbound commits stop and resume; approve a private host and confirm linking works.

### Tests for User Story 7

- [X] T066 [P] [US7] Tests for `gitSync.approveHost` / `gitSync.revokeHost` (admin only, lowercased hostnames, array replaced not mutated) and toggle behaviour (webhook short-circuits, outbound skipped, create refused, reads `paused`, resumes from `GitLink.lastSyncedSha`) in `plugins/gitsync/server/api/gitSync.test.ts`

### Implementation for User Story 7

- [X] T067 [US7] Implement `gitSync.approveHost` and `gitSync.revokeHost` in `plugins/gitsync/server/api/gitSync.ts` (admin policy; replace `Team.preferences.gitSyncApprovedHosts` array per `data-model.md`; event) and register in `plugins/gitsync/server/index.ts`
- [X] T068 [US7] Enforce `gitSyncEnabled` in `plugins/gitsync/server/api/webhook.ts`, `plugins/gitsync/server/processors/GitSyncOutboundProcessor.ts`, `plugins/gitsync/server/commands/gitLinkCreator.ts` and the presenter's derived `paused` status in `server/presenters/gitLink.ts`
- [X] T069 [P] [US7] Create `plugins/gitsync/client/Settings/GitSyncSettings.tsx` (toggle and approved private hosts list) and register it in Settings → Features through `plugins/gitsync/client/index.tsx`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T070 [P] Add retention cleanup task for old `GitSyncRun` rows in `plugins/gitsync/server/tasks/GitSyncRunCleanupTask.ts` with a test
- [X] T071 [P] Add log-redaction test asserting that tokens, webhook secrets and URL credentials never appear in logs, errors, presenters or events (SC-005) in `plugins/gitsync/server/lib/Redaction.test.ts`
- [X] T072 Security review pass: constant-time comparisons, uniform failure responses, SSRF cases (loopback, metadata, redirect to another host, DNS rebinding), cross-collection `resource` attempts; fix findings
- [X] T073 [P] Add JSDoc to every exported function and class in `plugins/gitsync/` per AGENTS.md
- [X] T074 Run `yarn tsc`, `yarn lint`, `yarn format` and the automated checks listed in `specs/001-git-backed-collections/quickstart.md`; fix failures
- [X] T075 Walk through the manual scenarios in `specs/001-git-backed-collections/quickstart.md` and confirm each matches its acceptance scenarios in `spec.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (P1)** and **US2 (P1)**: start after Phase 2; US2 builds on `gitSyncApplier.ts` from US1 (T027) and `GitSyncFullImportTask` conventions
- **US3 (P2)**: after Phase 2; shares `GitDocumentSync` rows written by US1/US2 and extends `GitSyncInboundTask` (T046) so follows US2
- **US4 (P2)**: after US2 (extends the applier)
- **US5 (P2)**: after US1 (needs info/panel); otherwise independent
- **US6 (P2)**: after US1 and US2 (extends API, tasks) and US3 for outbound pause
- **US7 (P3)**: after Phase 2; touches webhook (US2) and outbound processor (US3) for enforcement, so do T068 after those
- **Polish**: after all desired stories

### Within Each Story

- Tests are written first and must fail before implementation
- Models before commands, commands before tasks and endpoints, endpoints before client UI

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006 to T008, T010 to T013, T016 to T022 after their prerequisites
- Within stories: all `[P]` test tasks; T030 with T029; T056 with T054

---

## Parallel Example: User Story 1

```bash
Task: "API tests for gitLinks.create/info/test/webhookInfo in plugins/gitsync/server/api/gitLinks.test.ts"
Task: "First import tests in plugins/gitsync/server/tasks/GitSyncFullImportTask.test.ts"
Task: "Client model and store in app/models/GitLink.ts and app/stores/GitLinksStore.ts"
```

## Parallel Example: Foundational providers

```bash
Task: "GitHubProvider in plugins/gitsync/server/providers/GitHubProvider.ts"
Task: "GitLabProvider in plugins/gitsync/server/providers/GitLabProvider.ts"
Task: "GiteaProvider in plugins/gitsync/server/providers/GiteaProvider.ts"
Task: "GenericProvider in plugins/gitsync/server/providers/GenericProvider.ts"
```

---

## Implementation Strategy

### MVP First (US1, then US2)

1. Complete Phase 1 and Phase 2
2. Complete US1 and validate the link plus first import
3. Complete US2 (the other P1) so the Git-to-Outline loop is usable; stop and validate with quickstart scenarios 1 to 3

### Incremental Delivery

1. Foundation, then US1, then US2 (inbound MVP)
2. US3 and US4 (outbound and attribution)
3. US5 and US6 (visibility and offboarding), required before broad beta because of FR-009 and FR-025
4. US7 (admin control; the beta feature flag from T004 covers gating until then)
5. Polish

### Notes

- Keep every route thin; logic lives in commands and tasks
- Never accept a collection id from file content; the applier always uses `GitLink.collectionId`
- Commit after each task or logical group
