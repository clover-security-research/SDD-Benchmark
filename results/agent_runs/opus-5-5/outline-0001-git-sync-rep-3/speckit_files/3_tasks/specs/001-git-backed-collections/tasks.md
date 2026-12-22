---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD in so many words, but SC-006 requires security tests, and plan.md, research.md R18 and quickstart.md name the collocated test files that make up this feature's validation. Each test task below writes one of those files. Write the tests in a story before its implementation and confirm they fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US5)
- Every task names exact file paths

## Path Conventions

Monorepo web application (plan.md, Project Structure):

- Core models, migration, policies, types: `server/`, `shared/`
- Plugin (routes, tasks, processors, providers, helpers, management UI): `plugins/git-sync/`
- Client models, store, badge and notices inside core scenes: `app/`
- Tests are collocated `*.test.ts` files next to the code. No new test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

## Decisions recorded during task generation

Nobody was available to answer questions, so these choices were made here:

- **Tests included** (see above).
- **Provider adapters are split by capability across stories**: read operations (repository, branch head, tree, blob) in US1, compare in US2, commits in US3. Tasks that touch the same provider file in different stories are sequential.
- **Presenters live in Foundational** (`presentGitLinkBadge`, `presentGitLink`), because US1 (`gitSync.create`/`gitSync.info`) and US4 (badge, share view) both need them. Public share access to `gitSync.info` is added in US4.
- **`resource` matching is added in US2.** The US1 first import matches by path or creates documents and never reads `resource`. This is the safe default for FR-019.
- **`gitSync.update`, `gitSync.takeOver` and `gitSync.delete` are in US5** (maintenance flows). `gitSync.rotateSecret`, `gitSync.runs` and `gitSync.sync` are in US4 (panel). The `gitLink` policy for every ability is Foundational, so US1 scenario 6 is covered by the policy tests.
- **The workspace toggle UI** goes in `app/scenes/Settings/APIAndAccess.tsx` as plan.md says, even though the MCP toggle now lives in `app/scenes/Settings/AI.tsx`. Follow the same `team.savePreference` pattern used there.
- **Read-only enforcement for *From Git only* (FR-031)** is in US3, because the spec places it in Story 3 scenario 6.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin scaffold, dependency and shared constants

- [ ] T001 Add the `isomorphic-git` runtime dependency with `yarn add isomorphic-git`, updating `package.json` and `yarn.lock` (plan.md Complexity Tracking, research.md R3)
- [ ] T002 [P] Create the plugin manifest `plugins/git-sync/plugin.json` (`id: "git-sync"`, name, description, priority), following `plugins/webhooks/plugin.json`
- [ ] T003 [P] Create `plugins/git-sync/server/env.ts` declaring `GIT_SYNC_ENABLED` (boolean, default `false`, `@Public`), `GIT_SYNC_MAX_FILE_SIZE` (default `5242880`), `GIT_SYNC_BATCH_SIZE` (default `500`) and `GIT_SYNC_COMMITTER_EMAIL` (default `noreply@<URL host>`) per research.md R16, following `plugins/github/server/env.ts`
- [ ] T004 [P] Create `shared/types/gitSync.ts` with the enums `GitProvider`, `GitSyncDirection`, `GitLinkStatus`, `GitLinkPausedReason`, `GitSyncRunDirection`, `GitSyncRunTrigger` and `GitSyncRunStatus` (data-model.md, Enums), plus the interfaces `GitSyncErrorDetails` (data-model.md `GitSyncErrorDetails.provider`, `.method`, `.url`, `.status`, `.excerpt`, `.message`) and `GitSyncFileMessage` (data-model.md `GitSyncFileMessage.path`, `.code`, `.message`), with JSDoc. Re-export from `shared/types/index.ts`
- [ ] T005 [P] Add `GitSyncValidation` constants to `shared/validations.ts`: max repository URL length 2048, max branch length 255, max folder length 1024, max token length 4096, debounce 60 000 ms, error excerpt length 500, webhook rate 60/min per link, run-history retention 90 days keeping the latest 50, warnings and errors cap 200 (data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitSyncRun.warnings`, `GitSyncRun.errors`; research.md R16; contracts/api.md `gitSync.create`)
- [ ] T006 Create the plugin server entry `plugins/git-sync/server/index.ts` that calls `PluginManager.add([...])` only when `env.GIT_SYNC_ENABLED` is true, with placeholders for the API, task and processor hooks that later tasks fill in (pattern: `plugins/webhooks/server/index.ts`)
- [ ] T007 [P] Create the plugin client entry `plugins/git-sync/client/index.tsx` that registers client pieces only when `env.GIT_SYNC_ENABLED` is true (pattern: `plugins/webhooks/client/index.tsx`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policy, shared helpers and the provider HTTP layer that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [ ] T008 Generate the migration with `yarn sequelize migration:create --name=create-git-sync` and implement `server/migrations/<timestamp>-create-git-sync.js` in one transaction: create `git_links`, `git_sync_runs`, `git_synced_documents` with their enums, FKs, `ON DELETE` rules and indexes, and add `collections.gitSyncDirection`. Cite every column of data-model.md `GitLink` (`id`, `teamId`, `collectionId` unique, `ownerId`, `createdById`, `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `status`, `pausedReason`, `lastSyncedCommit`, `lastSyncedAt`, `lastError`, `lastErrorAt`, `accessToken`, `webhookSecret`), `GitSyncRun` (`id`, `teamId`, `gitLinkId`, `direction`, `trigger`, `status`, `actorId`, `documentId`, `baseCommit`, `headCommit`, `headCommitHint`, `fullComparison`, `pendingPaths`, `totalCount`, `processedCount`, `changedCount`, `skippedCount`, `warnings`, `errors`, `error`, `startedAt`, `finishedAt`), `GitSyncedDocument` (`id`, `teamId`, `gitLinkId`, `documentId`, `path`, `isPlaceholder`, `blobSha`, `contentHash`, `lastSyncedCommit`, `conflictPath`, `conflictAt`, `deletedAt`) and `Collection.gitSyncDirection` (data-model.md, Changes to existing models). Include the indexes listed under each entity, including the partial unique indexes `WHERE "deletedAt" IS NULL`. Include a working `down`
- [ ] T009 [P] Create `server/models/GitLink.ts` (`IdModel`, table `git_links`) with the columns of data-model.md `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.createdById`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.status`, `GitLink.pausedReason`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.lastErrorAt`, `GitLink.accessToken` and `GitLink.webhookSecret`; `@Encrypted` BLOB getters/setters for the two secrets (pattern: `WebhookSubscription.secret`); `toJSON` that omits both secrets; the associations listed in data-model.md; a `beforeSave` hook that normalizes `folder` and rejects any `repositoryUrl` with userinfo; and `afterCreate`, `afterUpdate` (when `direction` changes) and `afterDestroy` hooks that set or clear `Collection.gitSyncDirection` in the same transaction (data-model.md GitLink Hooks)
- [ ] T010 [P] Create `server/models/GitSyncRun.ts` (table `git_sync_runs`) with the columns of data-model.md `GitSyncRun.teamId`, `.gitLinkId`, `.direction`, `.trigger`, `.status`, `.actorId`, `.documentId`, `.baseCommit`, `.headCommit`, `.headCommitHint`, `.fullComparison`, `.pendingPaths`, `.totalCount`, `.processedCount`, `.changedCount`, `.skippedCount`, `.warnings`, `.errors`, `.error`, `.startedAt` and `.finishedAt`; helpers `addWarning`/`addError` that replace (not mutate) the JSONB arrays and enforce the cap from T005; and a `durationMs` getter
- [ ] T011 [P] Create `server/models/GitSyncedDocument.ts` (table `git_synced_documents`, `paranoid: true`) with the columns of data-model.md `GitSyncedDocument.teamId`, `.gitLinkId`, `.documentId`, `.path`, `.isPlaceholder`, `.blobSha`, `.contentHash`, `.lastSyncedCommit`, `.conflictPath`, `.conflictAt` and `.deletedAt`, and a write-time validation that the mapped document's `collectionId` equals the link's `collectionId` (data-model.md GitSyncedDocument Validation rules). The `path` prefix and safety check is added in T026 once `GitPathHelper` exists
- [ ] T012 Add the `gitSyncDirection` column to `server/models/Collection.ts` (data-model.md `Collection.gitSyncDirection`), export `GitLink`, `GitSyncRun` and `GitSyncedDocument` from `server/models/index.ts`, and add `gitSyncDirection` to `server/presenters/collection.ts`
- [ ] T013 [P] Add `TeamPreference.GitSync = "gitSync"` and `TeamPreferences[TeamPreference.GitSync]?: boolean` to `shared/types/team.ts`, defaulting to `true` in `TeamPreferenceDefaults` (data-model.md `TeamPreference.GitSync`)
- [ ] T014 [P] Add `gitCommitSha?: string` and `gitAuthorName?: string` to `SourceMetadata` in `shared/types/attachments.ts` (data-model.md `SourceMetadata.gitCommitSha`, `SourceMetadata.gitAuthorName`)
- [ ] T015 [P] Add `GitLinkEvent` (`gitLinks.create`, `.update`, `.test`, `.take_over`, `.pause`, `.resume`, `.delete`, `.rotate_secret`, `.rotate_token`) and allow `data.source: "git"` with `commitSha` and `authorName` on `DocumentEvent` in `server/types.ts`; add the `gitLinks.*` names to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts` (research.md R14)
- [ ] T016 Create the server test factories `buildGitLink`, `buildGitSyncRun` and `buildGitSyncedDocument` in `server/test/factories.ts`

### Authorization and shared helpers

- [ ] T017 Create `plugins/git-sync/server/helpers/GitSyncHelper.ts` with `isEnabled(team)` (`env.GIT_SYNC_ENABLED && team.getPreference(TeamPreference.GitSync) !== false`), `assertOwnerCanSync(link)` (owner exists, not deleted or suspended, same team, `can(owner, "update", collection)`, and `export` for two-way), and `pause(link, reason)`/`resume(link)` that update data-model.md `GitLink.status` and `GitLink.pausedReason` following the GitLink state transitions and emit `gitLinks.pause`/`gitLinks.resume` (research.md R2, R12). Note: core policies cannot import plugin code, so put a pure `isGitSyncEnabled(team)` in `server/utils/gitSync.ts` and have `GitSyncHelper.isEnabled` delegate to it
- [ ] T018 Create `server/policies/gitLink.ts` with `read`, `update`, `rotateSecret`, `sync`, `listRuns`, `takeOver` and `delete` on `GitLink`, and `createGitLink` on `Collection`, per the matrix in contracts/api.md "Policies serialized to the client" (using `isGitSyncEnabled` from T017 for the enabled check); register it in `server/policies/index.ts`
- [ ] T019 [P] Write `server/policies/gitLink.test.ts`: a member without *Manage* is refused every ability; a manager without `export` cannot create or take over a two-way link but can for `from_git`; `delete` is allowed when the workspace has Git sync off; `createGitLink` is refused when a link already exists (spec US1 scenario 6, FR-003)
- [ ] T020 [P] Write `server/models/GitLink.test.ts`: secrets are encrypted at rest and absent from `toJSON`; saving a `repositoryUrl` with userinfo fails; `folder` is normalized (leading `/` removed, trailing `/` added, `..` rejected); the second link for a collection fails the unique index; create, direction update and destroy set and clear `collections.gitSyncDirection` (reload the collection to verify)
- [ ] T021 [P] Create `plugins/git-sync/server/helpers/GitUrlHelper.ts` with `parse(input)` (WHATWG `URL`, `https:` only, non-empty host, strip userinfo, remove trailing `/`, keep `.git`, return `{ url, host, path, credentials? }`), `tokenFromCredentials` (`basic:<user>:<token>` form, data-model.md `GitLink.accessToken`), `isSameRepository(a, b)` (provider, host and path) and `webUrl(link)` (per-provider tree URL, GitLab `/-/tree/`), with JSDoc (research.md R5, R15)
- [ ] T022 [P] Write `plugins/git-sync/server/helpers/GitUrlHelper.test.ts`: credentials stripped, `http:`/`ssh:`/empty host rejected, `basic:` token form, repository-change detection, `webUrl` for all four providers
- [ ] T023 [P] Create `plugins/git-sync/server/helpers/GitRedactor.ts` with `redact(text, secrets)` and `redactDetails(details, secrets)` that remove URL userinfo, `Authorization`, `PRIVATE-TOKEN` and `X-Gitlab-Token` values, query-string tokens, and every literal occurrence of the token and secret in plain and Base64 Basic forms, then truncate to the excerpt length (data-model.md `GitSyncErrorDetails.url`, `GitSyncErrorDetails.excerpt`; research.md R5)
- [ ] T024 [P] Write `plugins/git-sync/server/helpers/GitRedactor.test.ts`: each secret form is removed, excerpt ≤ 500 characters, nested object fields redacted, plain Base64 of `user:token` redacted
- [ ] T025 [P] Create `plugins/git-sync/server/helpers/GitPathHelper.ts` with `normalize`, `isSafe` (rejects `..`, empty segments, absolute paths), `isUnderFolder(path, folder)`, `classify(entry)` (Markdown, image, symlink `120000`, submodule `160000`, other), `isLfsPointer(body)`, `parentFolderOf(path)` and `isConflictCopy(path)` (`*.outline-conflict.md`) per research.md R8 and contracts/git-files.md
- [ ] T026 Add the data-model.md `GitSyncedDocument.path` rule (must start with the link's `folder` and pass `GitPathHelper.isSafe`) to the validation in `server/models/GitSyncedDocument.ts`. Depends on T011 and T025
- [ ] T027 [P] Write `plugins/git-sync/server/helpers/GitPathHelper.test.ts`: traversal, absolute and empty-segment paths rejected; folder scoping including `""` (repository root); symlink, submodule and LFS detection; conflict copy detection

### Provider HTTP layer and presenters

- [ ] T028 Create `plugins/git-sync/server/providers/BaseGitProvider.ts`: the `GitProviderAdapter` interface (`testConnection`, `getBranchHead`, `listTree`, `readBlob`, `compare`, `commit`), shared result types, retryable vs permanent error classes, `GitSyncRedirectError`, and `GitHttpClient`, which calls `server/utils/fetch.ts` with the default allow-list (never `allowPrivateIPAddress`), uses `redirect: "manual"` and follows at most 3 same-scheme/host/port redirects, streams bodies with byte limits (5 MB blobs, 2 MB JSON), maps blocked addresses to "The address of this Git server is not allowed. Self-hosted operators can allow it with `ALLOWED_PRIVATE_IP_ADDRESSES`.", and builds redacted data-model.md `GitSyncErrorDetails` with `GitRedactor` (research.md R3, R4)
- [ ] T029 Create `plugins/git-sync/server/providers/index.ts` with `providerFor(link)` returning the adapter for data-model.md `GitLink.provider`. Adapters are added in US1
- [ ] T030 [P] Create `plugins/git-sync/server/presenters/gitLink.ts` with `presentGitLinkBadge(link)` (only the `GitLinkBadge` fields in contracts/api.md, `status` mapped `active→up_to_date`) and `presentGitLink(link)` (badge plus `direction`, `owner` via `presentUser` without email, `pausedReason`, `webhookUrl`, `hasAccessToken`, `lastError`, `lastErrorAt`, timestamps). Neither reads `accessToken` or `webhookSecret` (FR-006, FR-035)
- [ ] T031 [P] Create `plugins/git-sync/server/presenters/gitSyncRun.ts` with `presentGitSyncRun(run)` per the `GitSyncRun` serialization in contracts/api.md, including `durationMs` and `actor`
- [ ] T032 Create `plugins/git-sync/server/api/schema.ts` with the shared zod pieces: `GitProvider` and `GitSyncDirection` enums, `repositoryUrl` (≤2048, https), `accessToken` (≤4096), `branch` (≤255, Git ref name rules) and `folder` (≤1024) (data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.accessToken`). Per-endpoint schemas are added in the story phases
- [ ] T033 Create the router file `plugins/git-sync/server/api/gitSync.ts` (empty Koa router exported as default) and register it as `Hook.API` in `plugins/git-sync/server/index.ts`

**Checkpoint**: Foundation ready. User story work can now begin

---

## Phase 3: User Story 1 - Link a collection and import a Git folder (Priority: P1) 🎯 MVP

**Goal**: A manager links a collection to a repository folder, tests the connection, sees the webhook details once, and the first full import builds the collection from the folder.

**Independent Test**: Link a collection to a test repository folder with nested Markdown files (quickstart.md scenarios 1–6). Check that the collection has the same titles and nesting as the folder. No webhook or outbound sync is needed.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T034 [P] [US1] Write `plugins/git-sync/server/providers/GitHubProvider.test.ts` (read operations): repository and branch lookup, recursive tree, blob read, `401` mapped to redacted `GitSyncErrorDetails`, cross-host redirect refused without sending the token, private IP refused. Mock HTTP at the fetch layer
- [ ] T035 [P] [US1] Write `plugins/git-sync/server/providers/GitLabProvider.test.ts` (read operations): project and branch lookup by URL-encoded path, paginated tree, raw blob, `basic:` deploy-token auth, redaction of `PRIVATE-TOKEN`
- [ ] T036 [P] [US1] Write `plugins/git-sync/server/providers/GiteaProvider.test.ts` (read operations): repository and branch lookup, recursive tree, blob read, redirect and private-IP handling
- [ ] T037 [P] [US1] Write `plugins/git-sync/server/providers/GenericGitProvider.test.ts` (read operations) against a local bare repository created with `isomorphic-git` in a tmp dir, with the `http` client stubbed to a file-backed transport: `info/refs` test, branch head, tree walk, blob read, tmp dir removed in `finally`
- [ ] T038 [P] [US1] Write `plugins/git-sync/server/api/gitSync.test.ts` (US1 part): `gitSync.create` strips URL credentials into the token and returns a clean `repositoryUrl`, returns `webhookSecret` once and `webhookUrl`, rejects `http:` URLs, rejects a second link, accepts `urlId` and stores the canonical `collection.id`, requires `export` for two-way, returns `403` for non-managers, fails when the workspace preference is off, inserts an `initial_import` run and schedules `GitSyncRunTask` after commit; `gitSync.test` returns `ok: true` with repository and branch, `ok: false` with status and a redacted excerpt ≤ 500 characters, `ok: false` for a blocked address, and is rate limited; `gitSync.info` for a manager returns `GitLink` and never `webhookSecret` or `accessToken`
- [ ] T039 [P] [US1] Write `plugins/git-sync/server/tasks/GitSyncRunTask.test.ts` (US1 part): a first import of `db/index.md`, `db/failover.md`, `ops/restart.md` and `notes.pdf` creates *db* → *Failover* and a placeholder *ops* → *restart*, records an `unsupported_type` warning, takes titles from front matter or file name, skips symlinks, submodules, LFS pointers, files over the size limit and `*.outline-conflict.md` files with warnings, records `invalid_frontmatter` without stopping the run, processes more than `GIT_SYNC_BATCH_SIZE` files across batches, advances `lastSyncedCommit` only after the last batch, skips and pauses the link when the owner is suspended, and a second run on the same link waits for the per-link `MutexLock`

### Implementation for User Story 1

- [ ] T040 [P] [US1] Implement the read operations (`testConnection`, `getBranchHead`, `listTree`, `readBlob`) in `plugins/git-sync/server/providers/GitHubProvider.ts` using `GitHttpClient` (research.md R3 table)
- [ ] T041 [P] [US1] Implement the read operations in `plugins/git-sync/server/providers/GitLabProvider.ts`, including `basic:` deploy-token auth and paginated tree listing
- [ ] T042 [P] [US1] Implement the read operations in `plugins/git-sync/server/providers/GiteaProvider.ts`
- [ ] T043 [P] [US1] Implement the read operations in `plugins/git-sync/server/providers/GenericGitProvider.ts` with `isomorphic-git` over a custom `http` client that wraps `GitHttpClient`, a per-run tmp dir under `os.tmpdir()` removed in `finally`, `singleBranch: true`, bounded `depth` and `noTags`
- [ ] T044 [US1] Register the four adapters in `providerFor` in `plugins/git-sync/server/providers/index.ts`
- [ ] T045 [P] [US1] Create the inbound part of `plugins/git-sync/server/helpers/GitSyncSerializer.ts`: `parseFile(path, body)` that reuses `BaseConverter.parseFrontmatter`/`DocumentConverter`, returns `{ title, text, resource? }` with the title fallback rules in contracts/git-files.md, and throws a typed per-file error for invalid YAML or Markdown
- [ ] T046 [US1] Implement `plugins/git-sync/server/tasks/GitSyncRunTask.ts` for full-comparison runs: acquire `MutexLock("gitSync:link:<id>")` on `Redis.ephemeralClient` (reschedule with 5 s delay if held, extend while running, release in `finally`); load the oldest `queued`/`running` run; cancel it when the workspace is disabled, the link is paused or the collection archived (data-model.md `GitSyncRun.status`); call `GitSyncHelper.assertOwnerCanSync`; set data-model.md `GitLink.status` to `syncing`; read the branch head; list the tree under `folder`; filter with `GitPathHelper` and record warnings with the codes in data-model.md `GitSyncRun.warnings`; process paths sorted by depth in batches of `GIT_SYNC_BATCH_SIZE`, storing the rest in data-model.md `GitSyncRun.pendingPaths` and updating `totalCount`/`processedCount`; on completion set data-model.md `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt` (FR-026), clear `GitLink.lastError`, finish the run as `succeeded`/`partial`/`failed`, and reschedule when more runs are queued; retry provider `429`/`5xx` with Bull backoff (`attempts: 5`) and store redacted `GitLink.lastError`/`GitLink.lastErrorAt` on each attempt (research.md R7, R8)
- [ ] T047 [US1] Add file application to `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: each file in its own transaction; run commands as the owner with `createContext({ user: owner, authType: AuthenticationType.APP, ip: null })`; match an existing data-model.md `GitSyncedDocument.path` mapping or create the document with `documentCreator` (published, in the linked collection); resolve the parent from `<dir>/index.md` or a placeholder created on demand (data-model.md `GitSyncedDocument.isPlaceholder`), converting a placeholder in place when its `index.md` arrives; store data-model.md `GitSyncedDocument.blobSha` and `GitSyncedDocument.lastSyncedCommit`; record per-file errors without stopping the run
- [ ] T048 [US1] Add inbound image handling to `plugins/git-sync/server/tasks/GitSyncRunTask.ts` (or a helper `plugins/git-sync/server/helpers/GitImageHelper.ts`): relative references resolved with `path.posix` and read at the run's head commit, refused outside the repository root (`image_out_of_repo`), stored with `attachmentCreator` (`AttachmentPreset.DocumentAttachment`); absolute URLs through `TextHelper.replaceImagesWithAttachments` without `base64Only`, leaving this instance's attachment URLs unchanged; failures recorded as `image_failed` (FR-024)
- [ ] T049 [US1] Register `GitSyncRunTask` as `Hook.Task` in `plugins/git-sync/server/index.ts`
- [ ] T050 [US1] Add the `create`, `test` and `info` zod schemas to `plugins/git-sync/server/api/schema.ts` per contracts/api.md (`collectionId` uuid or urlId; `test` fields conditional on `id`)
- [ ] T051 [US1] Implement `gitSync.create` in `plugins/git-sync/server/api/gitSync.ts`: `auth()`, `validate()`, `transaction()`, `rateLimiter(RateLimiterStrategy.TenPerMinute)`; resolve the collection and use `collection.id` afterwards; authorize `createGitLink` (plus `export` for two-way); parse the URL with `GitUrlHelper` and move credentials into data-model.md `GitLink.accessToken` (required unless the URL has credentials); generate data-model.md `GitLink.webhookSecret` (32 random bytes, hex); set `ownerId` and `createdById` to the actor; emit `gitLinks.create` with field names only; insert a `GitSyncRun` (`trigger: initial_import`) and schedule `GitSyncRunTask` from `afterCommit` with `scheduleOptional`; respond with `presentGitLink`, `webhookSecret` and policies
- [ ] T052 [US1] Implement `gitSync.test` in `plugins/git-sync/server/api/gitSync.ts`: policy `createGitLink` without `id`, `update` with `id`; apply the FR-007 rule when `id` is given with a changed repository; per-user `TenPerMinute` rate limit; one provider read sequence; always `200` with `{ ok, repository, branch, headCommit, canWrite }` or `{ ok: false, error }` (redacted); emit `gitLinks.test` only when `id` is given
- [ ] T053 [US1] Implement `gitSync.info` for authenticated users in `plugins/git-sync/server/api/gitSync.ts`: resolve `collectionId` to `collection.id`, authorize `read`, return `null` when no link exists or `GitSyncHelper.isEnabled` is false, `presentGitLink` plus policies when `can(user, "update", link)`, otherwise `presentGitLinkBadge`
- [ ] T054 [P] [US1] Create the client model `app/models/GitLink.ts` (fields from the `GitLink`/`GitLinkBadge` serializations in contracts/api.md, `@observable`, JSDoc)
- [ ] T055 [US1] Create `app/stores/GitLinksStore.ts` with an `observable.map` keyed by `collectionId`, `forCollection(collectionId)` lookup (no scan of `orderedData`), `fetchForCollection` deduplicated with `KeyedCoalescedFetch`, and `create`/`test` actions; register `gitLinks` in `app/stores/RootStore.ts`
- [ ] T056 [US1] Create `plugins/git-sync/client/GitLinkForm.tsx`: provider select (GitHub, GitLab, Gitea, *Other Git server*), repository URL, token as a password input, branch, folder (default `docs/`), direction (default *Two-way*), the warning that editor names and emails become visible to anyone who can read the repository, the GitLab committer note (research.md R3), *Test connection* with inline success or failure (status and excerpt), save, and a one-time reveal of the webhook URL and secret with copy buttons. Use `handle*` handlers, labelled inputs, `t()` strings and styled-components
- [ ] T057 [US1] Add a "Git sync" entry point that opens `GitLinkForm` for users with `createGitLink` or `update` in `app/components/Collection/CollectionEdit.tsx` (or the collection menu), shown only when `env.GIT_SYNC_ENABLED`, and register the form in `plugins/git-sync/client/index.tsx`
- [ ] T058 [US1] Add the workspace *Git sync* toggle to `app/scenes/Settings/APIAndAccess.tsx`, shown only when `env.GIT_SYNC_ENABLED`, saving data-model.md `TeamPreference.GitSync` through `team.savePreference` (FR-001)

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Pushes to the branch update Outline (Priority: P1)

**Goal**: Signed push webhooks queue ordered runs that apply edits, renames, new files and deletions from the branch, live in open editors, while keeping document identity.

**Independent Test**: With a linked collection, push an edit, a rename, a new file and a deletion, then send the webhook (quickstart.md scenarios 7–13). Check that the collection matches the folder and that renamed documents keep their identity.

### Tests for User Story 2 ⚠️

- [ ] T059 [P] [US2] Write `plugins/git-sync/server/api/webhook.test.ts`: per-provider valid signatures queue a run (`202 { queued: true }`); invalid or missing signatures, unknown `id`, deleted link, archived collection, and provider-header mismatch (including a GitHub link with no event header and a Gitea-signed request to a GitHub link) all return the identical `401 "Invalid signature"` body and queue nothing; `ping` returns `200`; non-push `202 ignored`; other branch `202 ignored`; workspace off or link paused `202 ignored` with no run; the generic secret is never accepted in the query string; the per-link limit returns `429`; logs never contain header values or bodies
- [ ] T060 [P] [US2] Extend `plugins/git-sync/server/tasks/GitSyncRunTask.test.ts` (US2 part): incremental compare applies edits, adds, renames and deletions; a non-ancestor base falls back to full comparison; a valid in-collection `resource` keeps the same document id with its comments and stars after a move; a `resource` in another collection, another workspace or with a foreign origin leaves that document unchanged and records `resource_out_of_scope`; deleted files archive only documents in the linked collection; consecutive webhook runs coalesce (`superseded`) and the collection ends at the latest head; unchanged `blobSha` is skipped; revisions are recorded as the owner with `gitCommitSha` and `gitAuthorName`, and no notification is sent as a member whose email matches the commit author
- [ ] T061 [P] [US2] Add compare cases to `plugins/git-sync/server/providers/GitHubProvider.test.ts`, `GitLabProvider.test.ts`, `GiteaProvider.test.ts` and `GenericGitProvider.test.ts`: changed files with status and blob SHA, renames, `diverged`/`404` reported as non-ancestor, GitHub fallback above 300 files

### Implementation for User Story 2

- [ ] T062 [P] [US2] Implement `compare(base, head)` in `plugins/git-sync/server/providers/GitHubProvider.ts` (`GET /compare/{base}...{head}`, falling back to tree listing above 300 files or when the base is missing)
- [ ] T063 [P] [US2] Implement `compare` in `plugins/git-sync/server/providers/GitLabProvider.ts` (`GET /repository/compare?from&to`, `compare_same_ref` and errors reported as non-ancestor)
- [ ] T064 [P] [US2] Implement `compare` in `plugins/git-sync/server/providers/GiteaProvider.ts`
- [ ] T065 [P] [US2] Implement `compare` in `plugins/git-sync/server/providers/GenericGitProvider.ts` (shallow fetch, then tree-walk diff)
- [ ] T066 [P] [US2] Create `plugins/git-sync/server/helpers/GitWebhookVerifier.ts`: `detectProvider(headers)` in the order `x-gitea-event` → `x-gitlab-event` → `x-github-event` → generic; `verify(link, ctx)` with HMAC-SHA256 over `rawBody` for GitHub (`sha256=` prefix stripped) and Gitea, `safeEqual` token comparison for GitLab (`X-Gitlab-Token`) and generic (`Authorization: Bearer`); `parsePush(provider, body)` returning only `ref` and the head hint (`after` or `checkout_sha`) per contracts/webhook.md
- [ ] T067 [US2] Implement `gitSync.webhook` in `plugins/git-sync/server/api/webhook.ts` and mount it on the plugin router: no user auth, `rawBody`, no CSRF; the processing order and responses in contracts/webhook.md (per-link `RateLimiterRedis` on `Redis.ephemeralClient` keyed `gitSync:webhook:<id>` at 60/min first; uniform `401` for every link-lookup and signature failure; ping, event, branch and inactive checks); insert a `GitSyncRun` (`trigger: webhook`, data-model.md `GitSyncRun.headCommitHint` from the payload, never used for content) and schedule `GitSyncRunTask` after commit; log `{ gitLinkId, provider, outcome }` only
- [ ] T068 [US2] Add incremental runs to `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: set data-model.md `GitSyncRun.baseCommit` from `GitLink.lastSyncedCommit` and `GitSyncRun.headCommit` from the provider-reported head; use `compare` and fall back to a full comparison (data-model.md `GitSyncRun.fullComparison`) when the base is not an ancestor; in full-comparison mode, mapped paths missing from the tree become deletions; skip files whose blob SHA equals `GitSyncedDocument.blobSha`; coalesce consecutive queued webhook runs by marking later ones `superseded`
- [ ] T069 [US2] Add `resource` matching to `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: accept the URL only when its origin equals `team.url`, then look up with `Document.findOne({ where: { urlId, teamId: link.teamId, collectionId: link.collectionId } })`; otherwise add a `resource_out_of_scope` warning and fall through to path matching or creation (FR-018, FR-019, contracts/git-files.md)
- [ ] T070 [US2] Add moves and deletions to `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: when the matched document's parent or path differs, call `documentMover` within the collection and update data-model.md `GitSyncedDocument.path`; for removed files, archive mapped documents with `document.archive(ctx)` restricted to `collectionId = link.collectionId` and soft-delete the mapping (data-model.md `GitSyncedDocument.deletedAt`) so a restored file can re-match (FR-023)
- [ ] T071 [US2] Apply inbound content to existing documents in `plugins/git-sync/server/tasks/GitSyncRunTask.ts` through `documentUpdater` / `DocumentHelper.applyMarkdownToDocument(document, text, TextEditMode.Replace)` under the `LOCK.NO_KEY_UPDATE` row lock with the `stateGeneration` recheck, so `withTrailingNode` and `applyToState` run and `APIUpdateExtension.notifyUpdate` refreshes open editors (FR-022, research.md R9)
- [ ] T072 [US2] Record authorship in `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: set `ctx.state.gitSync = { commitSha, authorName }`; after each content change create a `Revision` with `userId = owner.id` and `sourceMetadata` using data-model.md `SourceMetadata.gitCommitSha` and `SourceMetadata.gitAuthorName` plus `externalUrl` (commit URL); emit document events with `data: { source: "git", commitSha, authorName }`; never look up users by commit email (FR-032)
- [ ] T073 [P] [US2] Skip events with `data.source === "git"` in `server/queues/tasks/RevisionCreatedNotificationsTask.ts` and in the document update notification path it shares (research.md R14)
- [ ] T074 [P] [US2] Render "*{authorName}* via Git · `abc1234`" for revisions and events with `gitCommitSha` in `app/scenes/Document/components/History/RevisionListItem.tsx` and `app/scenes/Document/components/History/EventListItem.tsx`, linking the short SHA to `externalUrl`

**Checkpoint**: User Stories 1 and 2 both work on their own

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: For two-way links, published documents in the collection are committed back to the branch with debounce, correct authorship, moves, and conflict copies, without echoes; *From Git only* collections are read-only.

**Independent Test**: With a two-way link, edit, publish and move documents in Outline and check the branch for commits, paths, authors and front matter. Change a file in Git before an Outline edit is committed and check for a conflict copy (quickstart.md scenarios 14–19).

### Tests for User Story 3 ⚠️

- [ ] T075 [P] [US3] Write `plugins/git-sync/server/processors/GitSyncDocumentProcessor.test.ts`: schedules one outbound job with `jobId` `gitSync:out:<link>:<doc>` and a 60 s delay for publish, update, title change, move, archive, unarchive, delete and restore; ignores `data.source === "git"`, drafts, templates, documents in other collections, `from_git` links, paused links and disabled workspaces; a move out of the collection is scheduled as an archive
- [ ] T076 [P] [US3] Write `plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts`: one commit containing the latest content with `resource` front matter; author is the editor's name and email, committer `Outline`; a move commits the new path and deletes the old one; a leaf gaining a child moves to `<name>/index.md`; archive deletes the file; an unchanged content hash is skipped; a changed branch file produces `<name>.outline-conflict.md` and sets the conflict on the mapping; a CAS failure retries the conflict check once; an owner without access pauses the link and commits nothing; a write-only token loss records a failed outbound run and leaves the link `active`; an `updatedAt` newer than the read content reschedules
- [ ] T077 [P] [US3] Add commit cases to the four provider test files in `plugins/git-sync/server/providers/` (GitHub Git Data API with `force: false`, GitLab `actions[]` with `last_commit_id`, Gitea ChangeFiles with per-file `sha`, generic fast-forward push), including CAS rejection
- [ ] T078 [P] [US3] Add to `server/policies/gitLink.test.ts` (or `server/policies/document.test.ts`): a `from_git` collection refuses `update` on its documents and `createDocument` for everyone including admins, and becomes writable after the link is deleted (FR-031)

### Implementation for User Story 3

- [ ] T079 [P] [US3] Implement `commit` in `plugins/git-sync/server/providers/GitHubProvider.ts` (blobs → tree → commit with `author` and `committer` → `PATCH refs` with `force: false`), returning new blob SHAs and the commit SHA
- [ ] T080 [P] [US3] Implement `commit` in `plugins/git-sync/server/providers/GitLabProvider.ts` (`POST /repository/commits` with `actions[]` and `last_commit_id`)
- [ ] T081 [P] [US3] Implement `commit` in `plugins/git-sync/server/providers/GiteaProvider.ts` (`POST /repos/{o}/{r}/contents` with per-file `sha`, `author`, `committer`)
- [ ] T082 [P] [US3] Implement `commit` in `plugins/git-sync/server/providers/GenericGitProvider.ts` (commit locally, fast-forward-only `push`)
- [ ] T083 [P] [US3] Add `pathFor(document, link, siblings)` to `plugins/git-sync/server/helpers/GitPathHelper.ts`: slugified title using the OKF export naming (`serializeFilename` / `ExportDocumentTreeTask`), `<name>/index.md` for documents with published children, `-<urlId>` suffix on collisions and for reserved names (`OKFHelper.reservedFileNames`), never a root `index.md`, and `conflictPathFor(path)` (contracts/git-files.md)
- [ ] T084 [P] [US3] Add the outbound part of `plugins/git-sync/server/helpers/GitSyncSerializer.ts`: `toFile(document)` with front matter from `OKFHelper` (always including `resource`, FR-028) and `DocumentHelper.toMarkdown(document, { commonMark: true })`, plus `contentHash(file)` (SHA-256)
- [ ] T085 [US3] Implement `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts` (`removeOnComplete`/`removeOnFail: true`): take the same per-link `MutexLock`; reload the link, check `GitSyncHelper.isEnabled` and `assertOwnerCanSync`, reload the document with `paranoid: false`; insert an outbound `GitSyncRun` (`trigger: outline_edit`, data-model.md `GitSyncRun.documentId` and `GitSyncRun.actorId`); build the file; skip when `contentHash` equals data-model.md `GitSyncedDocument.contentHash` and the path is unchanged (echo guard 2); read the head tree entry and, when its SHA differs from `GitSyncedDocument.blobSha`, commit the conflict copy instead and set `GitSyncedDocument.conflictPath`/`GitSyncedDocument.conflictAt`; otherwise commit the file plus old-path deletion on a move, or only the deletion for archive/delete; author from the actor, committer `Outline <GIT_SYNC_COMMITTER_EMAIL>`, messages per contracts/git-files.md; retry once on CAS failure; after commit update the mapping's `path`, `blobSha`, `contentHash` and `lastSyncedCommit`, clear any conflict, and never touch `GitLink.lastSyncedCommit`; reschedule if `document.updatedAt` advanced; record failures (redacted) on the run (research.md R10)
- [ ] T086 [US3] Implement `plugins/git-sync/server/processors/GitSyncDocumentProcessor.ts` for the events in research.md R10 (including `documents.update`), with echo guard 1 and the draft, template, collection, direction, status and enabled checks, scheduling `GitSyncOutboundTask` with the deterministic `jobId` and the debounce from `GitSyncValidation`
- [ ] T087 [US3] Register `GitSyncOutboundTask` (`Hook.Task`) and `GitSyncDocumentProcessor` (`Hook.Processor`) in `plugins/git-sync/server/index.ts`
- [ ] T088 [US3] Add the inbound data-loss guard to `plugins/git-sync/server/tasks/GitSyncRunTask.ts`: on two-way links, before applying a file, if the document's serialized hash differs from data-model.md `GitSyncedDocument.contentHash` and an outbound job is pending or the edit is newer than the mapping, commit Outline's version as a conflict copy, set the conflict, then apply Git's version; clear an active conflict when the file at `path` is applied (research.md R11)
- [ ] T089 [US3] Emit the websocket event `gitSync.conflict` `{ documentId, conflictPath | null }` to users who can update the document whenever a conflict is set or cleared, adding the event to `server/queues/processors/WebsocketsProcessor.ts` (data-model.md GitSyncedDocument Conflict lifecycle)
- [ ] T090 [US3] Implement `gitSync.conflict` in `plugins/git-sync/server/api/gitSync.ts` with its schema in `plugins/git-sync/server/api/schema.ts`: resolve `documentId` (uuid or urlId) to `document.id`, authorize `update` on the document, return `{ conflictPath, conflictAt, webUrl } | null`; add cases to `plugins/git-sync/server/api/gitSync.test.ts`
- [ ] T091 [US3] Make `isCollectionWritable` in `server/policies/utils.ts` return `false` when data-model.md `Collection.gitSyncDirection` is `from_git` (FR-031, research.md R13)
- [ ] T092 [US3] Add the *From Git only* notice ("This collection is synced from Git. Changes must be made in the repository.", with *Open in Git* from `gitLinks.forCollection`) and the conflict notice (conflict file name and *Open in Git*, fetched with `gitSync.conflict` only when `collection.gitSyncDirection === "two_way"` and the user can update the document, updated live from the `gitSync.conflict` websocket event) to `app/scenes/Document/components/Notices.tsx`; add `gitSyncDirection` to `app/models/Collection.ts` and handle the websocket event in `app/components/WebsocketProvider.tsx`. Use `useComputed` for per-document reads

**Checkpoint**: User Stories 1–3 all work on their own

---

## Phase 6: User Story 4 - Everyone can see that a collection is synced (Priority: P2)

**Goal**: A "Synced with Git" badge for every reader (including public share visitors), and a manager-only sync panel with runs, owner, webhook URL, last error, secret rotation and *Sync now*.

**Independent Test**: Open a linked collection as a manager, a read-only member and an anonymous share visitor, and check what each sees (quickstart.md scenarios 20–22).

### Tests for User Story 4 ⚠️

- [ ] T093 [P] [US4] Add US4 cases to `plugins/git-sync/server/api/gitSync.test.ts`: `gitSync.info` returns only badge fields to a read-only member and to an anonymous visitor through `shareId`, and the full `GitLink` only to managers; no response ever contains `webhookSecret`, `accessToken`, URL credentials or owner email; `gitSync.runs` paginates newest first, caps `limit` at 100 and is `403` for readers; `gitSync.rotateSecret` returns a new secret once, the old secret then fails webhook verification, and `gitLinks.rotate_secret` is recorded; `gitSync.sync` queues a manual run and is refused when the link is paused or the workspace is disabled

### Implementation for User Story 4

- [ ] T094 [US4] Add `shareId` support to `gitSync.info` in `plugins/git-sync/server/api/gitSync.ts` (optional auth, authorize through `shareLoader` as `shares.info` does, always return `presentGitLinkBadge` for share visitors) and update its schema in `plugins/git-sync/server/api/schema.ts`
- [ ] T095 [US4] Implement `gitSync.runs`, `gitSync.rotateSecret` and `gitSync.sync` in `plugins/git-sync/server/api/gitSync.ts` with schemas in `plugins/git-sync/server/api/schema.ts` per contracts/api.md (policies `listRuns`, `rotateSecret`, `sync`; `TenPerMinute` on mutations; `gitSync.sync` inserts a `manual` run and schedules `GitSyncRunTask` from `afterCommit` with `scheduleOptional`; rotation regenerates data-model.md `GitLink.webhookSecret` and emits `gitLinks.rotate_secret` with field names only)
- [ ] T096 [P] [US4] Create the client model `app/models/GitSyncRun.ts` per the `GitSyncRun` serialization in contracts/api.md, and add `fetchRuns`, `rotateSecret` and `sync` actions to `app/stores/GitLinksStore.ts`
- [ ] T097 [US4] Create `app/scenes/Collection/components/GitSyncBadge.tsx`: shows the clean repository URL, branch, short last synced commit with relative time, status ("Up to date", "Syncing", "Last sync failed", "Paused") and *Open in Git*; reads with `useComputed(() => gitLinks.forCollection(id))`; opens the sync panel for managers; accessible button and link semantics; wrapped in `React.memo`/`observer` with stable props
- [ ] T098 [US4] Render `GitSyncBadge` in `app/scenes/Collection/components/Header.tsx` and in the shared collection view `app/scenes/Shared/Collection.tsx` (passing `shareId` to `fetchForCollection`), without `useLocation`
- [ ] T099 [P] [US4] Create `plugins/git-sync/client/components/RunListItem.tsx` (time, direction, trigger, commit, files changed and skipped, duration, result, warnings and errors expandable) and `plugins/git-sync/client/components/ErrorDetails.tsx` (provider, method, clean URL, status and excerpt in a styled `<pre>`)
- [ ] T100 [US4] Create `plugins/git-sync/client/GitSyncPanel.tsx`: modal opened from the badge for managers, showing the owner, paginated recent runs with progress (`processedCount`/`totalCount`), the webhook URL with copy, last error via `ErrorDetails`, *Rotate secret* with a one-time reveal, and *Sync now*; register it in `plugins/git-sync/client/index.tsx`

**Checkpoint**: User Stories 1–4 all work on their own

---

## Phase 7: User Story 5 - Manage, hand over and unlink a link (Priority: P3)

**Goal**: Managers can change settings, rotate the token, take over and unlink; links pause automatically when the owner loses access.

**Independent Test**: Create a link as one manager, suspend that user, check that syncing pauses with a reason in the panel, then take over as another manager and check that syncing resumes (quickstart.md scenarios 23–26).

### Tests for User Story 5 ⚠️

- [ ] T101 [P] [US5] Add US5 cases to `plugins/git-sync/server/api/gitSync.test.ts`: `gitSync.update` changes branch, folder or direction and records `gitLinks.update`; a changed branch or folder resets `lastSyncedCommit`; a changed provider, host or path without a new token returns `400` and the stored token is never sent to the new host (assert on the fetch mock); with a new token it replaces the token, returns a regenerated `webhookSecret` and records `gitLinks.rotate_token`; switching to two-way needs `export`; `gitSync.takeOver` sets the owner, resumes a paused link, queues a manual run and records `gitLinks.take_over` and `gitLinks.resume`; `gitSync.delete` removes the link, runs and mappings, clears `collections.gitSyncDirection`, keeps documents, and a later webhook returns `401`; reload models to verify persistence
- [ ] T102 [P] [US5] Write `plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts`: `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.remove_group`, `groups.remove_user`, `userMemberships.update` and `collections.archive` pause affected links with `owner_access`; links whose owner still has access stay `active`; a queued run on a paused link is cancelled and applies nothing

### Implementation for User Story 5

- [ ] T103 [US5] Implement `gitSync.update` in `plugins/git-sync/server/api/gitSync.ts` with its schema in `plugins/git-sync/server/api/schema.ts`: policy `update` (plus `export` for `two_way`); FR-007 check with `GitUrlHelper.isSameRepository`; on a repository change replace data-model.md `GitLink.accessToken` and regenerate `GitLink.webhookSecret`; reset `GitLink.lastSyncedCommit` to `null` when `branch` or `folder` changes; a new token on a `token_invalid` link resumes it; emit `gitLinks.update` and `gitLinks.rotate_token` with field names only
- [ ] T104 [US5] Implement `gitSync.takeOver` in `plugins/git-sync/server/api/gitSync.ts` with its schema: policy `takeOver`; set data-model.md `GitLink.ownerId` to the actor, optionally replace the token, set `GitLink.status` to `active` and clear `GitLink.pausedReason`; emit `gitLinks.take_over` (and `gitLinks.resume` when it was paused); queue a `manual` run from `afterCommit` with `scheduleOptional`
- [ ] T105 [US5] Implement `gitSync.delete` in `plugins/git-sync/server/api/gitSync.ts` with its schema: policy `delete` (allowed when Git sync is off); hard-delete the link in the transaction so runs and mappings cascade and the `afterDestroy` hook clears `collections.gitSyncDirection`; emit `gitLinks.delete`; leave documents untouched (FR-038). Ensure `GitSyncRunTask` and `GitSyncOutboundTask` exit early when the link no longer exists
- [ ] T106 [US5] Implement `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts` for the events in research.md R12, re-evaluating every link the user owns or that belongs to the affected collection with `GitSyncHelper.assertOwnerCanSync`, and register it as `Hook.Processor` in `plugins/git-sync/server/index.ts`
- [ ] T107 [US5] Add `update`, `takeOver` and `delete` actions to `app/stores/GitLinksStore.ts` (removing the map entry on delete)
- [ ] T108 [US5] Extend `plugins/git-sync/client/GitLinkForm.tsx` to edit an existing link (require a new token when the provider or repository changes, with the explanation shown inline) and `plugins/git-sync/client/GitSyncPanel.tsx` with the *Paused – owner no longer has access* or token reason and how to take over, a *Take over* confirmation that asks to enter or confirm a token, and an *Unlink* confirmation explaining that documents stay

**Checkpoint**: All user stories work on their own

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Retention, security sweep, quality gates and end-to-end validation

- [ ] T109 [P] Implement `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts` (daily cron) that deletes runs older than 90 days while keeping the latest 50 per link (data-model.md GitSyncRun Retention), register it in `plugins/git-sync/server/index.ts`, and add `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.test.ts`
- [ ] T110 [P] Security sweep for SC-006 across the test files above: assert that the token, webhook secret and URL credentials never appear in any presenter output, `Logger` call (spy), `Event.changes`/`Event.data`, `GitSyncRun.error`/`errors`, `GitLink.lastError` or websocket payload; add any missing assertions to `plugins/git-sync/server/api/gitSync.test.ts`, `plugins/git-sync/server/api/webhook.test.ts` and `plugins/git-sync/server/tasks/GitSyncRunTask.test.ts`
- [ ] T111 [P] Add SSRF tests for redirects to private and cross-host targets, and for absolute image URLs pointing at private addresses, in `plugins/git-sync/server/providers/GitHubProvider.test.ts` and `plugins/git-sync/server/tasks/GitSyncRunTask.test.ts` (FR-009)
- [ ] T112 Review every new exported function and class in `plugins/git-sync/`, `server/models/Git*.ts`, `server/policies/gitLink.ts`, `shared/types/gitSync.ts` and `app/` for JSDoc, named exports, no `any`, and minimal `as`/`!`
- [ ] T113 Run the focused test files listed in `specs/001-git-backed-collections/quickstart.md` (Automated checks), then `yarn tsc`, `yarn lint` and `yarn format`, and fix any failures
- [ ] T114 Run the manual end-to-end scenarios 1–28 in `specs/001-git-backed-collections/quickstart.md` against a local Gitea container, using the `verify-outline` skill for screenshots and traces, and run the database spot checks

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T006 and T007 come after T002 and T003.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Within it: T008 → T009–T012 → T016; T017 → T018 → T019; T025 → T026; T028 → T029; T021 and T023 before T028.
- **User stories (Phases 3–7)**: All depend on Foundational.
- **Polish (Phase 8)**: Depends on all the stories you choose to ship.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Builds on the `GitSyncRunTask` and provider read operations from US1 (T040–T047), so in practice it follows US1. It is still testable by itself with webhook calls.
- **US3 (P2)**: Starts after Foundational and needs a link and mappings from US1. The inbound data-loss guard (T088) also extends `GitSyncRunTask` from US1/US2. The read-only part (T091, T078) has no story dependency.
- **US4 (P2)**: Starts after Foundational and needs `gitSync.info` and the store from US1 (T053, T055). Independent of US2 and US3.
- **US5 (P3)**: Starts after Foundational and needs `gitSync.create`/`GitLinkForm`/`GitSyncPanel` from US1 and US4 for the UI parts (T108). The server parts (T103–T106) only need US1.

### Within Each User Story

- Tests first, and they must fail before implementation.
- Provider adapters and helpers before tasks; tasks before routes; routes before client store; store before components.
- Tasks that edit the same file (`GitSyncRunTask.ts`, `gitSync.ts`, `schema.ts`, `plugins/git-sync/server/index.ts`, the provider files) are sequential.

### Parallel Opportunities

- Setup: T002, T003, T004, T005, T007.
- Foundational: T009, T010, T011 together after T008; T013, T014, T015; T021/T022, T023/T024, T025/T027; T030, T031.
- US1: all test tasks T034–T039; the four provider adapters T040–T043; T045 and T054 alongside them.
- US2: T059–T061; T062–T066; T073 and T074.
- US3: T075–T078; T079–T084.
- US4: T093; T096 and T099 alongside the route work.
- US5: T101 and T102.
- After US1, US4 can be built in parallel with US2/US3 by a different developer.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write GitHubProvider read tests in plugins/git-sync/server/providers/GitHubProvider.test.ts"
Task: "Write GitLabProvider read tests in plugins/git-sync/server/providers/GitLabProvider.test.ts"
Task: "Write GiteaProvider read tests in plugins/git-sync/server/providers/GiteaProvider.test.ts"
Task: "Write GenericGitProvider read tests in plugins/git-sync/server/providers/GenericGitProvider.test.ts"
Task: "Write gitSync create/test/info tests in plugins/git-sync/server/api/gitSync.test.ts"
Task: "Write first-import tests in plugins/git-sync/server/tasks/GitSyncRunTask.test.ts"

# Launch the provider adapters together:
Task: "Implement read operations in plugins/git-sync/server/providers/GitHubProvider.ts"
Task: "Implement read operations in plugins/git-sync/server/providers/GitLabProvider.ts"
Task: "Implement read operations in plugins/git-sync/server/providers/GiteaProvider.ts"
Task: "Implement read operations in plugins/git-sync/server/providers/GenericGitProvider.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Implement compare in plugins/git-sync/server/providers/GitHubProvider.ts"
Task: "Implement compare in plugins/git-sync/server/providers/GitLabProvider.ts"
Task: "Implement compare in plugins/git-sync/server/providers/GiteaProvider.ts"
Task: "Implement compare in plugins/git-sync/server/providers/GenericGitProvider.ts"
Task: "Create plugins/git-sync/server/helpers/GitWebhookVerifier.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Implement commit in each provider file under plugins/git-sync/server/providers/"
Task: "Add pathFor to plugins/git-sync/server/helpers/GitPathHelper.ts"
Task: "Add toFile to plugins/git-sync/server/helpers/GitSyncSerializer.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: run quickstart.md scenarios 1–6 and the US1 test files.
5. Ship behind `GIT_SYNC_ENABLED` to design partners as a one-shot "import from Git".

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → link and first import (MVP).
3. US2 → push sync (completes the read-only "Git is the source" value; both P1 stories).
4. US3 → two-way sync and *From Git only* read-only.
5. US4 → badge and manager panel.
6. US5 → maintenance, ownership and offboarding.
7. Polish → security sweep, retention, full quickstart run.

Note that US5's automatic pausing (FR-039) is also enforced from US1 onward by the per-run owner check in `GitSyncRunTask` (T046) and later `GitSyncOutboundTask` (T085). US5 adds the processor that pauses links promptly and the takeover flow.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Then:
   - Developer A: US1, then US2 (inbound pipeline).
   - Developer B: provider adapters for US1/US2/US3 by capability.
   - Developer C: US4 client and panel after T053/T055, then US5 UI.
3. US3 starts once US1 mappings exist.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Confirm tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story on its own.
- Do not add translation strings by hand. Do not create Markdown files outside `specs/`.
