---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-sync-collections/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan (Technical Context, Constitution gate 10), research.md R18 and quickstart.md name the collocated Vitest files to write, and R18 requires explicit negative tests for FR-009 to FR-014, FR-019, FR-020, FR-024, FR-034 and FR-040 to FR-041. Decision recorded (nobody available to confirm): tests are written in the same story phase as the code, before or alongside the implementation, rather than as a strict test-first gate.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field citations**: Constraints for persisted fields and value objects are defined once in [data-model.md](./data-model.md). Tasks cite them as `data-model.md` `Entity.field` and do not restate them. A task states a constraint only when it narrows or adds to the canonical rule.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Outline monorepo (plan.md "Structure Decision"): server plugin in `plugins/git-sync/`, core models, migrations, policies and presenters in `server/`, shared types in `shared/`, client in `app/`. Tests are collocated `*.test.ts` files (no new test directories).

## Story order and decisions recorded during task generation

- Story phases follow spec priority: US1 (P1), US2 (P1), US3 (P2), US4 (P2), US6 (P2), US5 (P3), US7 (P3). Story labels keep the spec's numbering.
- The nullable `revisions.userId` / `documents.lastModifiedById` change and the notification guard for unverified Git actors are placed in **Foundational**, not US4. Reason: US1 and US2 already write content from Git, and FR-024 forbids attributing those writes to a member even before provider verification (US4) exists.
- `collections.sourceControlled` is created in Foundational (the `GitLink` hooks write it), while the read-only policy that uses it is in US3.
- The first full import (US1) and push sync (US2) share one inbound pipeline. US1 builds the create path for a first import. US2 adds update, move, archive, `resource` matching, images, ordering and the webhook.
- The sync panel (FR-007 progress display) is delivered with US5. Until then, US1 shows run status from `gitLinks.info` (`status`, `lastSyncedAt`) in the settings dialog.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin scaffold and shared validation helpers

- [X] T001 Create plugin manifest `plugins/git-sync/plugin.json` (`{ "id": "git-sync", "name": "Git sync" }`), following `plugins/webhooks/plugin.json`
- [X] T002 [P] Create `plugins/git-sync/server/env.ts` declaring `GIT_SYNC_ENABLED` (boolean, default `false` during beta) following the `plugins/github/server/env.ts` pattern (research.md R2)
- [X] T003 Create `plugins/git-sync/server/index.ts` that registers nothing unless `env.GIT_SYNC_ENABLED` is true, with placeholders for `Hook.API`, `Hook.Processor` and `Hook.Task` registrations via `PluginManager.add` (pattern: `plugins/webhooks/server/index.ts`)
- [X] T004 [P] Create `plugins/git-sync/shared/GitSyncUtils.ts` exporting the `GitProvider` enum (data-model.md `GitLink.provider`), `GitSyncDirection` enum (data-model.md `GitLink.direction`), and validators/normalizers `isValidBranchName` (data-model.md `GitLink.branch`) and `normalizeFolder` (data-model.md `GitLink.folder`), with JSDoc on every export
- [X] T005 [P] Write unit tests for branch validation and folder normalization (including `..`, NUL, leading `/`, `""` root and default `docs/`) in `plugins/git-sync/shared/GitSyncUtils.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, schema, models, policies, the protected HTTP client and provider read API that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types

- [X] T006 [P] Add `TeamPreference.GitSync = "gitSync"` (data-model.md "Changes to existing models" `TeamPreference`) to `shared/types/team.ts` and its typed entry in `TeamPreferences`, and add `TeamPreferenceDefaults[TeamPreference.GitSync] = false` (beta default, research.md R2) in `shared/constants.ts`
- [X] T007 [P] Add `AuthenticationType.GitSync = "gitSync"` (data-model.md "Changes to existing models" `AuthenticationType`) in `shared/types/auth.ts`
- [X] T008 [P] Add the `GitAuthorship` interface (data-model.md `GitAuthorship.authorName`, `GitAuthorship.authorEmail`, `GitAuthorship.commitSha`, `GitAuthorship.verified`, `GitAuthorship.gitLinkId`) and `git?: GitAuthorship` on `SourceMetadata` (data-model.md "Changes to existing models" `SourceMetadata`) in `shared/types/attachments.ts`
- [X] T009 [P] Add `NotificationEventType.GitSyncAttention = "gitSync.attention"` (data-model.md "Changes to existing models" `NotificationEventType`) in `shared/types/notifications.ts`, including any default-subscription map that every enum value must appear in
- [X] T010 [P] Add `GitSyncEvent` to the `Event` union in `server/types.ts` with names `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.takeOver`, `gitSync.paused`, `gitSync.run` and the `gitSync.run` data shape (data-model.md "Changes to existing models" `Event` union, and the `gitSync.run`/`gitSync.updated` data rules below that table)

### Database migrations

- [X] T011 Create migration `server/migrations/<ts>-create-git-sync-tables.js` (via `yarn sequelize migration:create --name=create-git-sync-tables`) creating `git_links` with every column, type, nullability, default and FK of data-model.md `GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.repositoryKey`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.status`, `GitLink.pausedReason`, `GitLink.accessToken`, `GitLink.accessTokenUsername`, `GitLink.webhookSecret`, `GitLink.repositoryVisibility`, `GitLink.showOnPublicShares`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.consecutiveFailures`, `GitLink.createdAt`, `GitLink.updatedAt` and the four `GitLink` indexes; `git_sync_runs` per data-model.md `GitSyncRun.id`, `GitSyncRun.gitLinkId`, `GitSyncRun.teamId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.fromCommit`, `GitSyncRun.toCommit`, `GitSyncRun.documentId`, `GitSyncRun.counts`, `GitSyncRun.warnings`, `GitSyncRun.errorSummary`, `GitSyncRun.errorDetail`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.durationMs`, `GitSyncRun.createdAt`, `GitSyncRun.updatedAt` and its index; and `git_sync_files` per data-model.md `GitSyncFile.id`, `GitSyncFile.gitLinkId`, `GitSyncFile.documentId`, `GitSyncFile.path`, `GitSyncFile.blobSha`, `GitSyncFile.commitSha`, `GitSyncFile.kind`, `GitSyncFile.conflictPath`, `GitSyncFile.conflictCommitSha`, `GitSyncFile.conflictAt`, `GitSyncFile.createdAt`, `GitSyncFile.updatedAt` and its three indexes. `down` drops the tables and enum types
- [X] T012 [P] Create migration `server/migrations/<ts>-nullable-revision-document-authors.js` dropping NOT NULL on `revisions.userId` and `documents.lastModifiedById` (data-model.md "Changes to existing models" `revisions.userId`, `documents.lastModifiedById`)
- [X] T013 [P] Create migration `server/migrations/<ts>-add-collection-source-controlled.js` adding `collections.sourceControlled` (data-model.md "Changes to existing models" `collections.sourceControlled`)

### Models

- [X] T014 [P] Create `server/models/GitSyncRun.ts` (extends `IdModel`) with attributes, enum types and `belongsTo GitLink` per data-model.md `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.fromCommit`, `GitSyncRun.toCommit`, `GitSyncRun.documentId`, `GitSyncRun.counts`, `GitSyncRun.warnings`, `GitSyncRun.errorSummary`, `GitSyncRun.errorDetail`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.durationMs`; type `counts` and `warnings` with interfaces (warning `code` union from data-model.md `GitSyncRun.warnings`), cap `warnings` at the canonical limit in an `addWarning` method that appends a `truncated` warning once, and add `RedactedRequestError` interface (data-model.md `RedactedRequestError.method`, `RedactedRequestError.url`, `RedactedRequestError.status`, `RedactedRequestError.excerpt`, `RedactedRequestError.code`, `RedactedRequestError.at`) for `errorDetail`
- [X] T015 [P] Create `server/models/GitSyncFile.ts` (extends `IdModel`) with attributes and `belongsTo GitLink`/`Document` per data-model.md `GitSyncFile.gitLinkId`, `GitSyncFile.documentId`, `GitSyncFile.path`, `GitSyncFile.blobSha`, `GitSyncFile.commitSha`, `GitSyncFile.kind`, `GitSyncFile.conflictPath`, `GitSyncFile.conflictCommitSha`, `GitSyncFile.conflictAt`, and methods `setConflict(path, commitSha)` / `clearConflict()` that replace (not mutate) values
- [X] T016 Create `server/models/GitLink.ts` (extends `IdModel`, not paranoid) with attributes per data-model.md `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.repositoryKey`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.status`, `GitLink.pausedReason`, `GitLink.repositoryVisibility`, `GitLink.showOnPublicShares`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.consecutiveFailures`; `@Encrypted` columns data-model.md `GitLink.accessToken`, `GitLink.accessTokenUsername`, `GitLink.webhookSecret` (secret generated with `crypto.randomBytes` in a `beforeValidate` on create); associations to `Team`, `Collection`, `User` (owner), `hasMany GitSyncRun`, `hasMany GitSyncFile`; model-level validators for data-model.md `GitLink.branch` and `GitLink.folder` using `plugins/git-sync/shared/GitSyncUtils.ts`; and a `webhookUrl` getter (data-model.md "Model methods")
- [X] T017 Implement static `GitLink.parseRepositoryUrl(url, token?)` in `server/models/GitLink.ts` following data-model.md `GitLink` "Validation rules" for `GitLink.repositoryUrl`, `GitLink.repositoryKey`, `GitLink.accessToken` and `GitLink.accessTokenUsername` (credentials removed via `new URL()`, separate token wins, provider-specific path parsing)
- [X] T018 Implement `link.isSyncable()` in `server/models/GitLink.ts` (data-model.md "Model methods": status in `active`/`error` per data-model.md `GitLink.status`, owner active, collection not archived, `GIT_SYNC_ENABLED` and `TeamPreference.GitSync` on)
- [X] T019 Add `afterCreate`/`afterUpdate`/`afterDestroy` hooks in `server/models/GitLink.ts` that set `Collection.sourceControlled` (data-model.md "Changes to existing models" `collections.sourceControlled`) to `link exists && direction === fromGit` (data-model.md `GitLink.direction`) in the same transaction (research.md R15)
- [X] T020 Export `GitLink`, `GitSyncRun`, `GitSyncFile` from `server/models/index.ts`, add `sourceControlled` attribute to `server/models/Collection.ts`, and add `hasOne GitLink` to `Collection` (not included in default scopes)
- [X] T021 Change `server/models/Revision.ts` (`userId: string | null`, `user: User | null`) and `server/models/Document.ts` (`lastModifiedById: string | null`, `updatedBy: User | null`) per data-model.md "Changes to existing models" `revisions.userId` and `documents.lastModifiedById`, then fix every reader reported by `yarn tsc` across `server/` (presenters, commands, tasks, emails, collaboration) so a null user is handled without crashing
- [X] T022 [P] Update `server/presenters/document.ts` and `server/presenters/revision.ts` to present `updatedBy`/`createdBy` as `null` when absent and to include `sourceMetadata.git` (data-model.md `GitAuthorship.authorName`, `GitAuthorship.commitSha`, `GitAuthorship.verified`), omitting data-model.md `GitAuthorship.authorEmail` in any presenter used for public shares
- [X] T023 [P] Update `app/models/Revision.ts` and `app/models/Document.ts` so `createdBy`/`updatedBy` are nullable and `sourceMetadata.git` is typed, then fix every client reader reported by `yarn tsc` in `app/` (history list, document meta, insights) to render without a user
- [X] T024 Make notification tasks skip events whose `actorId` is null and whose `data.git` is set (research.md R10), at minimum in `server/queues/tasks/RevisionCreatedNotificationsTask.ts` and `server/queues/tasks/DocumentPublishedNotificationsTask.ts`, and make `server/queues/processors/NotificationsProcessor.ts` tolerate a null actor
- [X] T025 [P] Add tests for null-actor Git events producing no notifications in `server/queues/tasks/RevisionCreatedNotificationsTask.test.ts` and `server/queues/tasks/DocumentPublishedNotificationsTask.test.ts`
- [X] T026 [P] Add factories `buildGitLink`, `buildGitSyncRun`, `buildGitSyncFile` to `server/test/factories.ts` (defaults satisfy data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitSyncFile.path`)
- [X] T027 Write model tests in `server/models/GitLink.test.ts`: URL credential separation and precedence (spec US1 scenario 2), invalid URLs/branches/folders rejected, encrypted columns not readable in raw SQL, unique `(teamId, repositoryKey, branch, folder)` and `(collectionId)`, `sourceControlled` hook on create/update/destroy, `isSyncable` truth table

### Policies

- [X] T028 Add `readGitLink` (= `read`) and `manageGitLink` (= `update` on the collection, plus `GIT_SYNC_ENABLED` and `TeamPreference.GitSync` on) abilities in `server/policies/collection.ts` (research.md R14), and add tests in `server/policies/collection.test.ts` for Read, Edit, Manage, admin and guest members

### Protected HTTP client, redaction and providers (read side)

- [X] T029 [P] Implement `GitRedactor` in `plugins/git-sync/server/utils/GitRedactor.ts` (research.md R5 removal list) producing `RedactedRequestError` values whose data-model.md `RedactedRequestError.url` and `RedactedRequestError.excerpt` are credential-free and whose data-model.md `RedactedRequestError.excerpt` respects its canonical size limit
- [X] T030 [P] Write `plugins/git-sync/server/utils/GitRedactor.test.ts`: exact, URL-encoded and Base64 `user:token` forms, `user:password@` in URLs (including inside `Location`), `Authorization`/`Cookie`/`Set-Cookie`/`PRIVATE-TOKEN`/`X-*-Token` headers, sensitive query parameters, excerpt truncation at the limit
- [X] T031 Implement `GitHttpClient` in `plugins/git-sync/server/utils/GitHttpClient.ts` wrapping `server/utils/fetch.ts`: never passes `allowPrivateIPAddress`, uses `redirect: "manual"` and reports 3xx as `code: "redirect"`, enforces byte limits while streaming (2 KB error excerpt, 1 MB blob, 10 MB JSON), maps blocked-address/DNS/connect/TLS/timeout errors on blocked or unknown hosts to the single fixed message and `code: "blockedAddress"` with empty excerpt (data-model.md `RedactedRequestError.code`, `RedactedRequestError.excerpt`), runs every error through `GitRedactor`, and logs only link id, provider, method and credential-free URL
- [X] T032 [P] Write `plugins/git-sync/server/utils/GitHttpClient.test.ts`: loopback and `169.254.169.254` refused with the generic message, redirect not followed and token not sent to the `Location` host, oversized bodies stop reading at the limit, error excerpt redacted
- [X] T033 Define `BaseGitProvider` in `plugins/git-sync/server/providers/BaseGitProvider.ts` with abstract `getRepository()` (visibility per data-model.md `GitLink.repositoryVisibility`, default branch), `getHead(branch)`, `listTree(sha, folder)` (path → blob SHA, mode, type), `getBlob(sha, maxBytes)`, `getCommitAuthorship(sha, path)` and `commitChanges(...)`, response parsing with zod schemas (no casts), and a `GitProviderFactory.forLink(link)` keyed by data-model.md `GitLink.provider`
- [X] T034 [P] Implement read methods (`getRepository`, `getHead`, `listTree` with `truncated` sub-tree fallback, `getBlob`) in `plugins/git-sync/server/providers/GitHubProvider.ts` (research.md R3)
- [X] T035 [P] Implement read methods (keyset-paginated tree, raw blobs, project path encoding for subgroups) in `plugins/git-sync/server/providers/GitLabProvider.ts` (research.md R3)
- [X] T036 [P] Implement read methods (paginated tree) in `plugins/git-sync/server/providers/GiteaProvider.ts`, used for both `gitea` and `other` (research.md R3)
- [X] T037 Build the in-memory fake repository `plugins/git-sync/server/__mocks__/FakeGitProvider.ts` serving the GitHub, GitLab and Gitea endpoints from research.md R3 and R4 through `server/test/msw.ts`, with helpers to push commits, rename and delete files, sign commits, race the head and return error statuses
- [X] T038 [P] Write provider read tests in `plugins/git-sync/server/providers/GitHubProvider.test.ts`, `GitLabProvider.test.ts` and `GiteaProvider.test.ts` against `FakeGitProvider` (tree pagination, truncated trees, blob size cap, auth headers never in URLs)

### Sync infrastructure

- [X] T039 [P] Implement `GitSyncScope` in `plugins/git-sync/server/utils/GitSyncScope.ts` (research.md R9): asserts `document.teamId`/`collectionId` equal the link's, parent in same collection and not deleted, and operation in the allowed set; throws otherwise. Add `plugins/git-sync/server/utils/GitSyncScope.test.ts` with negative cases for another collection, another team and a deleted parent
- [X] T040 [P] Implement `OKFTreeMapper` inbound mapping in `plugins/git-sync/server/utils/OKFTreeMapper.ts` per `contracts/okf-git-layout.md` "File selection" and "Tree mapping" (only paths under data-model.md `GitLink.folder`, `index.md`, sibling `a.md`, implicit folder parents for data-model.md `GitSyncFile.kind` `folder`, ignored and skipped entries with warning codes from data-model.md `GitSyncRun.warnings`), front matter parsing with `js-yaml` `JSON_SCHEMA`, and `resource` URL parsing (origin must equal `team.url`, path `/doc/<slug>-<urlId>`)
- [X] T041 [P] Write `plugins/git-sync/server/utils/OKFTreeMapper.test.ts` covering the tree mapping table, LFS pointers, submodules, symlinks, `*.outline-conflict.md`, `log.md`, bundle root `index.md`, invalid front matter, foreign-origin `resource`
- [X] T042 Implement `GitSyncRunner` helper in `plugins/git-sync/server/utils/GitSyncRunner.ts`: per-link `MutexLock` (`server/utils/MutexLock.ts` on `Redis.ephemeralClient`) on key `gitSync:link:<id>` with extension, `gitSync:dirty:<id>` flag set when the lock is held and re-run loop by the holder (research.md R7), plus `startRun`/`finishRun` that set data-model.md `GitSyncRun.status`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.durationMs` and emit the `gitSync.run` event

**Checkpoint**: Foundation ready. `yarn tsc` passes with nullable author columns. User story implementation can now begin.

---

## Phase 3: User Story 1 - Link a collection to a Git folder and import it (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a repository folder, tests the connection, saves, receives the webhook URL and secret, and a first full import builds the collection tree.

**Independent Test**: Link a collection to a folder with nested Markdown files with and without front matter. The document tree matches the folder tree, and no credential appears in any non-manager response, log or event (quickstart.md scenarios 1 to 4).

### Tests for User Story 1

- [X] T043 [P] [US1] Write API tests in `plugins/git-sync/server/api/gitLinks.test.ts` for `gitLinks.create`, `gitLinks.test` and `gitLinks.info`: manager success with secret returned once, Read/Edit members get 403 on create/test/update/delete, collection slug input stores canonical `collectionId`, duplicate `(repositoryKey, branch, folder)` error never names the other collection, workspace toggle off rejects with the `feature()` error, `gitLinks.test` 401 returns status and redacted message, token never in any response or `gitSync.created` event data
- [X] T044 [P] [US1] Write first-import tests in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: spec US1 scenario 3 tree (*Runbooks* → *db* → *Failover*, *Backup*), implicit folder parent, title from front matter then H1 then file name, run recorded with `trigger: initial`, no run when the link is not syncable

### Implementation for User Story 1

- [X] T045 [P] [US1] Create zod schemas in `plugins/git-sync/server/api/schema.ts` for `gitLinks.create`, `gitLinks.test`, `gitLinks.info` and `gitLinks.update` per `contracts/api.md`, validating data-model.md `GitLink.provider`, `GitLink.repositoryUrl` (https only), `GitLink.branch`, `GitLink.folder` (default `docs/`), `GitLink.direction` (default `twoWay`) and `GitLink.showOnPublicShares` (default `false`), with `collectionId` accepting UUID or `urlId`
- [X] T046 [P] [US1] Implement presenters `presentGitLinkBadge` and `presentGitLinkManager` in `plugins/git-sync/server/presenters/gitLink.ts` per `contracts/api.md` "Presented shapes" (`openInGitUrl` built per provider; manager adds `owner`, `webhookUrl`, `hasToken`, `hasWebhookSecret` and data-model.md `GitLink.lastError`; never the token, and data-model.md `GitLink.webhookSecret` only when explicitly passed for `create`/`rotateSecret`)
- [X] T047 [US1] Implement `gitLinks.test` in `plugins/git-sync/server/api/gitLinks.ts` (`auth()`, `feature(TeamPreference.GitSync)`, `validate`, `rateLimiter(RateLimiterStrategy.TenPerMinute)`, `authorize(user, "manageGitLink", collection)`, `authType` APP or API only): runs `getRepository` + `getHead` through `GitHttpClient` and returns `{ ok, repositoryVisibility, defaultBranch, headCommit }` or `{ ok: false, status, message, code }` per `contracts/api.md`
- [X] T048 [US1] Implement `gitLinks.create` in `plugins/git-sync/server/api/gitLinks.ts`: load collection, use `collection.id` afterwards, `GitLink.parseRepositoryUrl`, create with `ownerId = user.id` in `transaction()`, record data-model.md `GitLink.repositoryVisibility` from a provider read when reachable, emit `gitSync.created` (no secrets), queue `GitSyncInboundTask({ trigger: "initial" })` from `afterCommit` with non-fatal scheduling, respond with `presentGitLinkManager` plus `webhookSecret` and `policies`
- [X] T049 [US1] Implement `gitLinks.info` in `plugins/git-sync/server/api/gitLinks.ts`: `authorize(user, "readGitLink", collection)` and return manager or badge shape by ability, with missing collection, unreadable collection and missing link all throwing the same `NotFoundError` (FR-041)
- [X] T050 [US1] Implement the create path of `gitSyncApplier` in `plugins/git-sync/server/commands/gitSyncApplier.ts` (research.md R8): in a transaction per batch of 1,000, create documents in path order with parents first through a `createContext({ user: owner, transaction, authType: AuthenticationType.GitSync })` actor, convert with `DocumentConverter.convert(..., "text/markdown")`, call `GitSyncScope` before each write, set `createdById` = owner and `sourceMetadata.createdByName` and `sourceMetadata.git` (data-model.md `GitAuthorship.verified` = false at this stage, `GitAuthorship.authorName`, `GitAuthorship.authorEmail`, `GitAuthorship.commitSha`, `GitAuthorship.gitLinkId`), publish to the collection, create a revision immediately with null `userId`, and write data-model.md `GitSyncFile.path`, `GitSyncFile.blobSha`, `GitSyncFile.commitSha`, `GitSyncFile.kind`
- [X] T051 [US1] Implement `GitSyncInboundTask` in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` (extends `BaseTask`, `attempts: 5`, exponential backoff): checks `isSyncable` (records a `skipped` or `paused` run otherwise), runs inside `GitSyncRunner`, reads head and tree from the provider (never the payload), diffs against `GitSyncFile` rows, fetches changed blobs with the 1 MB cap, applies via `gitSyncApplier`, records data-model.md `GitSyncRun.trigger`, `GitSyncRun.fromCommit`, `GitSyncRun.toCommit` and `GitSyncRun.counts`, and advances data-model.md `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt` only after the whole run applied
- [X] T052 [US1] Register the `gitLinks` router and `GitSyncInboundTask` in `plugins/git-sync/server/index.ts`
- [X] T053 [P] [US1] Show the Git sync workspace toggle to admins in `app/scenes/Settings/Security.tsx` (only when the server reports the `git-sync` plugin as enabled), saving `preferences.gitSync`, and confirm `server/routes/api/teams/schema.ts` accepts `preferences.gitSync`
- [X] T054 [P] [US1] Create client models `app/models/GitLink.ts` and `app/models/GitSyncRun.ts` mirroring the badge/manager and run shapes in `contracts/api.md`
- [X] T055 [US1] Create `app/stores/GitLinksStore.ts` (fetch by collection with `KeyedCoalescedFetch`, `create`, `test`, `update`, `delete`) and register it in `app/stores/RootStore.ts`
- [X] T056 [US1] Create `app/components/Collection/GitSync/GitSyncSettings.tsx`: provider select, repository URL, token (never prefilled, shows "set / not set"), branch, folder (default `docs/`), direction (*Two-way* default, *From Git only*), **Test connection** with inline result, save, then a one-time display of webhook URL and secret with copy buttons, and current status/last synced time; labelled form fields and accessible dialog semantics
- [X] T057 [US1] Add a "Git sync…" action for users with `manageGitLink` in `app/actions/definitions/collections.tsx` that opens `GitSyncSettings`, hidden when the workspace toggle is off

**Checkpoint**: User Story 1 is functional. A manager can link, test and import (quickstart.md scenarios 1 to 4).

---

## Phase 4: User Story 2 - Pushes to the branch update Outline (Priority: P1)

**Goal**: Authenticated webhooks from GitHub, GitLab, Gitea and generic hooks trigger runs that bring the collection to the branch head, with updates, moves and archives applied in order and pushed live to open editors.

**Independent Test**: Push commits that add, modify, rename and delete files under the folder, plus one to another branch and one outside the folder. Only in-folder changes on the linked branch reach the collection, each with a revision (quickstart.md scenarios 5 to 9).

### Tests for User Story 2

- [X] T058 [P] [US2] Write `plugins/git-sync/server/api/webhook.test.ts`: valid GitHub, GitLab, Gitea/Forgejo/Gogs and generic (Bearer, header, `token` query) requests return `202` and queue once; missing/wrong signature, provider mismatch, unknown id, deleted link, plugin off and workspace toggle off return identical `404 {"ok":false}` and queue nothing; other branch returns `202` and queues nothing; ping returns `202`; rejections logged without body, headers or secret; rate limit returns `429`
- [X] T059 [P] [US2] Extend `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: update in place with a revision, rename keeps document id/stars/comments (blob match and `resource` match), `resource` pointing to another collection or a missing document leaves it untouched and imports new with `resourceOutsideCollection`/`resourceNotFound`, duplicate `resource` warning, removed file archives (never destroys), `massArchive` warning, folder deleted archives all, forged payload file lists ignored, two pushes in quick succession end at the later head with no interleaving, interrupted run resumes without reapplying files, push of more than 1,000 files processed in batches, oversize and invalid files skipped with warnings while the rest applies

### Implementation for User Story 2

- [X] T060 [US2] Implement `gitLinks.webhook` in `plugins/git-sync/server/api/webhook.ts` per `contracts/webhook.md`: detect scheme from headers, reject headers that do not match data-model.md `GitLink.provider`, verify with the existing `validateWebhook` middleware (`server/middlewares/validateWebhook.ts`, `safeEqual`) using the decrypted data-model.md `GitLink.webhookSecret`, check both feature gates, early-ignore `ref` other than `refs/heads/<branch>`, queue `GitSyncInboundTask({ trigger: "webhook", receivedAt })` with `jobId gitSync:in:<id>`, record a `paused` run when the link is paused, return `202 {"ok":true}` or the uniform `404 {"ok":false}`
- [X] T061 [US2] Add per-link (60/min) and per-IP (300/min) `rateLimiter` keys to the webhook route and register it in `plugins/git-sync/server/index.ts` with raw body available for HMAC
- [X] T062 [US2] Extend the diff in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` with change classification (create, update on changed data-model.md `GitSyncFile.blobSha`, archive for missing paths, move when a removed and added path share a blob SHA or the added file's `resource` resolves to the removed path's document), path-order processing, re-check of the branch inside the task, the `massArchive` warning, the 1,000-file batches with per-batch `GitSyncFile` progress, and `onFailed` that increments data-model.md `GitLink.consecutiveFailures` and sets data-model.md `GitLink.status` to `error` at the canonical threshold
- [X] T063 [US2] Implement update, move and archive paths in `plugins/git-sync/server/commands/gitSyncApplier.ts`: load the document with `lock: transaction.LOCK.UPDATE`, replace content with `DocumentHelper.applyMarkdownToDocument` (uses `withTrailingNode` and `DocumentHelper.applyToState`) so `APIUpdateExtension` notifies open editors, create a revision immediately, move with `documentMover` guarded by `GitSyncScope` (target collection must be the link's), archive one by one with `archiveWithCtx`, and keep `sourceMetadata.git` on the document and revision
- [X] T064 [US2] Implement `resource` matching in `plugins/git-sync/server/commands/gitSyncApplier.ts` (research.md R8 "Matching"): only documents with `collectionId = link.collectionId`, not deleted and not already matched in the run; otherwise warn and create; duplicate `resource` resolved by path order with `duplicateResource` warning
- [X] T065 [US2] Implement image handling in `plugins/git-sync/server/commands/gitSyncApplier.ts` (research.md R8 "Images"): relative paths resolved with `path.posix.normalize` and refused outside the repository root (`imageOutsideRepository`), in-repo images read with `getBlob` at the same commit and stored via `attachmentCreator` within the team attachment limit, absolute `http(s)` URLs passed to `UploadAttachmentFromUrlTask`, failures keep the original URL and add `imageFailed`
- [X] T066 [P] [US2] Add image tests (in-repo, `../../` traversal, absolute URL, oversize) to `plugins/git-sync/server/commands/gitSyncApplier.test.ts`

**Checkpoint**: User Stories 1 and 2 work. Git is a working one-way source for the collection.

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: For two-way links, published edits, creates and moves are committed to the branch at most once per document per 60 seconds, with conflict copies instead of overwrites. *From Git only* collections are read-only for content.

**Independent Test**: In a two-way collection, edit, publish, move and create documents and check one commit per document per window with the correct author. Change the file in Git first to see a conflict copy. Switch to *From Git only* and confirm read-only content with working comments (quickstart.md scenarios 10 to 12).

### Tests for User Story 3

- [X] T067 [P] [US3] Write `plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts`: three edits within 60 s produce one commit with editor author and Outline committer, hidden email uses the no-reply address, first commit carries `resource`, move is a single commit, leaf gaining a child moves to `Title/index.md` in the same commit, file changed in Git produces `<name>.outline-conflict.md` and a conflict notice, head race retried once, archive deletes and restore re-creates the file, commit returning as a push creates no revision
- [X] T068 [P] [US3] Write `plugins/git-sync/server/processors/GitSyncOutboundProcessor.test.ts`: drafts, private/unpublished documents, templates, `fromGit` links, paused links and events with `authType === gitSync` schedule nothing
- [X] T069 [P] [US3] Add `sourceControlled` cases to `server/policies/document.test.ts`: `update`, `move`, `archive`, `delete` denied; `read`, `comment`, `share`, `star`, `subscribe`, `download` unchanged

### Implementation for User Story 3

- [X] T070 [P] [US3] Implement `commitChanges` (blobs, tree, commit with author and committer, `PATCH` ref with `force: false`) in `plugins/git-sync/server/providers/GitHubProvider.ts` (research.md R4)
- [X] T071 [P] [US3] Implement `commitChanges` with `actions` and `last_commit_id` in `plugins/git-sync/server/providers/GitLabProvider.ts` (research.md R4, committer limitation recorded)
- [X] T072 [P] [US3] Implement `commitChanges` via ChangeFiles with per-file `sha` and `from_path` in `plugins/git-sync/server/providers/GiteaProvider.ts` (research.md R4)
- [X] T073 [US3] Add outbound naming to `plugins/git-sync/server/utils/OKFTreeMapper.ts` per `contracts/okf-git-layout.md` "Outbound file naming" (`serializeFilename`, ` (n)` collisions, `OKFHelper.isReservedFileName`, keep existing data-model.md `GitSyncFile.path` until rename or move, conflict copy path for data-model.md `GitSyncFile.conflictPath`) with tests in `plugins/git-sync/server/utils/OKFTreeMapper.test.ts`
- [X] T074 [US3] Implement `gitSyncCommitter` in `plugins/git-sync/server/commands/gitSyncCommitter.ts`: build content with `OKFHelper.frontmatter` (writes `resource`) plus `DocumentHelper.toMarkdown(document, { commonMark: true })` with absolute attachment redirect URLs, preserve unknown front matter keys of the existing file, author from `lastModifiedById` with the FR-026 no-reply rule (`TeamPreference.EmailDisplay`), committer `Outline <noreply@host>`, message and `Outline-Document` trailer per `contracts/okf-git-layout.md` "Commit metadata"; compare the branch blob SHA with data-model.md `GitSyncFile.blobSha` and write a conflict copy plus `setConflict` (data-model.md `GitSyncFile.conflictPath`, `GitSyncFile.conflictCommitSha`, `GitSyncFile.conflictAt`) when they differ; on success update data-model.md `GitSyncFile.blobSha`, `GitSyncFile.commitSha`, `GitLink.lastSyncedCommit` and clear any conflict
- [X] T075 [US3] Implement `GitSyncOutboundTask` in `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts`: re-reads document state, checks `isSyncable` and data-model.md `GitLink.direction` = `twoWay`, runs inside `GitSyncRunner`, calls `gitSyncCommitter`, records an outbound run with data-model.md `GitSyncRun.documentId` and `GitSyncRun.trigger` = `edit`, retries once on a 409/422 head race
- [X] T076 [US3] Implement `GitSyncOutboundProcessor` in `plugins/git-sync/server/processors/GitSyncOutboundProcessor.ts` (research.md R11): handles `documents.publish`, `documents.update`, `documents.title_change`, `documents.move`, `documents.archive`, `documents.restore` and permanent delete, ignores sync-originated events, drafts, unpublished documents and templates, and schedules `GitSyncOutboundTask` with `jobId gitSync:out:<documentId>` and a 60 s delay; register the processor and task in `plugins/git-sync/server/index.ts`
- [X] T077 [US3] Deny `update`, `move`, `archive`, `delete` and content-edit abilities when `document.collection?.sourceControlled` is true in `server/policies/document.ts` (research.md R15), and add `sourceControlled` to `server/presenters/collection.ts` and `app/models/Collection.ts`
- [X] T078 [US3] Add `gitLinks.dismissConflict` (`{ documentId }`, requires `update` on the document, clears via `clearConflict`) to `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts`, and add `gitConflict` (from data-model.md `GitSyncFile.conflictPath`, `GitSyncFile.conflictCommitSha`, `GitSyncFile.conflictAt`) to `server/presenters/document.ts` only for users with `update`; add tests to `plugins/git-sync/server/api/gitLinks.test.ts`
- [X] T079 [US3] Show the "This document is edited in Git" notice for `sourceControlled` collections and the conflict notice with a **Dismiss** button (calls `gitLinks.dismissConflict`) for editors in `app/scenes/Document/components/Notices.tsx`, using the existing `Notice` component
- [X] T080 [US3] Add `gitLinks.update` direction change handling in `plugins/git-sync/server/api/gitLinks.ts` so switching to or from `fromGit` updates `collection.sourceControlled` through the model hook (minimal update needed by this story; the full update endpoint is T090)

**Checkpoint**: Two-way sync works, and *From Git only* is read-only in Outline.

---

## Phase 6: User Story 4 - Correct and honest authorship (Priority: P2)

**Goal**: Git changes are credited to a member only when the provider verifies the commit signature and the signer's verified email matches an active member. Everything else shows "Name via Git".

**Independent Test**: Push commits whose author email matches a member with and without a verified signature, and from a suspended member. Check revision history, "last edited by", the activity feed and notifications (quickstart.md scenarios 13 and 14).

### Tests for User Story 4

- [X] T081 [P] [US4] Write `plugins/git-sync/server/utils/GitAuthorshipResolver.test.ts`: unsigned matching email → unverified, verified signature with exact case-insensitive email of an active member → member, suspended member → unverified, `other` provider → always unverified, more than 100 changed files falls back to the head commit, per-run cache hit
- [X] T082 [P] [US4] Extend `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: verified commit sets `revisions.userId`, `documents.lastModifiedById` and event `actorId` to the member and sends notifications normally; unverified sets them to null and sends no notification as the member

### Implementation for User Story 4

- [X] T083 [P] [US4] Implement `getCommitAuthorship(sha, path)` (latest commit touching the path, signature verification and signer email) in `plugins/git-sync/server/providers/GitHubProvider.ts`, `GitLabProvider.ts` and `GiteaProvider.ts` (research.md R10), returning unverified for `other`
- [X] T084 [US4] Implement `GitAuthorshipResolver` in `plugins/git-sync/server/utils/GitAuthorshipResolver.ts` producing `GitAuthorship` values (data-model.md `GitAuthorship.authorName` with control characters removed and length capped, `GitAuthorship.authorEmail`, `GitAuthorship.commitSha`, `GitAuthorship.verified`, `GitAuthorship.gitLinkId`) and the attributed member, matching emails by exact case-insensitive equality within the workspace and only active, non-suspended users
- [X] T085 [US4] Use `GitAuthorshipResolver` in `plugins/git-sync/server/commands/gitSyncApplier.ts` so verified changes set revision `userId`, document `lastModifiedById` and event `actorId` to the member, and unverified ones keep them null with `data.git` set
- [X] T086 [P] [US4] Render "Name via Git" (with an "unverified" tooltip and claimed email for collection readers when `verified` is false) in `app/scenes/Document/components/History/RevisionListItem.tsx`, `app/scenes/Document/components/History/EventListItem.tsx` and `app/scenes/Document/components/Insights.tsx`
- [X] T087 [P] [US4] Render "last edited by Name via Git" in the document meta component that shows `updatedBy` (located by the T023 `yarn tsc` fallout, e.g. `app/components/DocumentMeta.tsx`)

**Checkpoint**: Authorship is verifiable and never forged.

---

## Phase 7: User Story 6 - Ownership, offboarding and take over (Priority: P2)

**Goal**: Links pause when the owner is suspended, removed or demoted, or when the collection is archived or the workspace toggle is turned off. Managers are notified, any manager can take over or manage the link, and unlinking deletes credentials.

**Independent Test**: Suspend the owner of an active link, push, then take over as another manager and push again. Unlink and replay a webhook (quickstart.md scenarios 16 and 17).

### Tests for User Story 6

- [X] T088 [P] [US6] Write `plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts` and `plugins/git-sync/server/processors/GitSyncCollectionProcessor.test.ts`: owner suspend/delete/demote pauses links and notifies managers; pushes while paused record `paused` runs and change nothing; owner losing *Manage* but still active keeps syncing; collection archive pauses and restore resumes with catch-up; collection delete removes the link row; toggle off/on pauses and resumes
- [X] T089 [P] [US6] Extend `plugins/git-sync/server/api/gitLinks.test.ts` for `gitLinks.update`, `gitLinks.rotateSecret`, `gitLinks.sync`, `gitLinks.takeOver` and `gitLinks.delete`: non-owner manager edits recorded with them as actor and only changed field names in event data, takeOver requires exactly one of `token`/`confirmToken` and fails when the stored token fails, catch-up run queued, `sync` refused while paused, delete hard-deletes the row with encrypted columns, runs and files while documents remain, later webhook gets `404`, MCP auth refused on credential endpoints

### Implementation for User Story 6

- [X] T090 [US6] Complete `gitLinks.update` in `plugins/git-sync/server/api/gitLinks.ts` and `schema.ts`: changes to data-model.md `GitLink.branch` or `GitLink.folder` delete `GitSyncFile` rows, reset data-model.md `GitLink.lastSyncedCommit` and queue `trigger: folderChange`; a new token is tested before clearing data-model.md `GitLink.status` `error`; data-model.md `GitLink.showOnPublicShares` editable; emit `gitSync.updated` with changed field names only
- [X] T091 [US6] Implement `link.pause(ctx, reason)`, `link.takeOver(ctx, { token? })` and `link.rotateSecret(ctx)` in `server/models/GitLink.ts` (data-model.md "Model methods" and "State transitions"; data-model.md `GitLink.pausedReason` set only while paused), emitting `gitSync.paused`, `gitSync.takeOver` and `gitSync.updated`
- [X] T092 [US6] Add `gitLinks.rotateSecret`, `gitLinks.sync`, `gitLinks.takeOver` and `gitLinks.delete` to `plugins/git-sync/server/api/gitLinks.ts` and `schema.ts` per `contracts/api.md` (TenPerMinute limits, MCP refused for credential endpoints, catch-up run `trigger: takeOver`, delete clears `sourceControlled` and emits `gitSync.deleted`)
- [X] T093 [US6] Implement `GitSyncOwnerProcessor` in `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts` for `users.suspend`, `users.delete` and `users.demote` (pause with `ownerInactive`, notify managers) and register it in `plugins/git-sync/server/index.ts`
- [X] T094 [US6] Implement `GitSyncCollectionProcessor` in `plugins/git-sync/server/processors/GitSyncCollectionProcessor.ts` for collection archive (pause `collectionArchived`), restore (resume plus `trigger: resume` run), delete (destroy link) and `teams.update` toggling `preferences.gitSync` (pause or resume `featureDisabled`), and register it in `plugins/git-sync/server/index.ts`
- [X] T095 [US6] Add `server/emails/templates/GitSyncAttentionEmail.tsx` whose `beforeSend` reloads the recipient and returns false when unsubscribed from `NotificationEventType.GitSyncAttention` or missing, plus `GitSyncAttentionEmail.test.tsx` asserting the mailer is not called for an unsubscribed recipient
- [X] T096 [US6] Add a `notifyManagers(link, reason)` helper in `plugins/git-sync/server/utils/GitSyncNotifier.ts` that creates in-app `GitSyncAttention` notifications and emails for users with *Manage* on the collection, called on pause and when `GitSyncInboundTask`/`GitSyncOutboundTask` set data-model.md `GitLink.status` to `error`
- [X] T097 [US6] Add owner display, **Take over** (token re-entry or confirm), rotate token, rotate secret (shows the new secret once), **Sync now** and **Unlink** (with confirmation) controls to `app/components/Collection/GitSync/GitSyncSettings.tsx`, and matching methods in `app/stores/GitLinksStore.ts`
- [X] T098 [US6] Show a paused or error notice with the reason and a link to the Git settings for managers in `app/scenes/Collection/components/Notices.tsx`

**Checkpoint**: Offboarding is one step, and managers can recover a paused link.

---

## Phase 8: User Story 5 - Readers see where content comes from (Priority: P3)

**Goal**: Readers see a **Synced with Git** badge and a sync panel with recent runs. Public share visitors see the badge only. Managers see owner, webhook URL and full errors.

**Independent Test**: View a linked collection as a manager, a reader, a non-member and an anonymous share visitor (quickstart.md scenario 15).

### Tests for User Story 5

- [X] T099 [P] [US5] Extend `plugins/git-sync/server/api/gitLinks.test.ts` for `gitLinks.runs` (readers get runs without `errorDetail` and without provider-sourced warning messages; managers get `errorDetail`; pagination; non-member gets not found)
- [X] T100 [P] [US5] Add tests to `server/routes/api/shares/shares.test.ts`: collection share includes `gitLink` badge only for public repositories or `showOnPublicShares`, never runs, owner, webhook URL, errors or author emails

### Implementation for User Story 5

- [X] T101 [US5] Add `presentGitLinkRuns` to `plugins/git-sync/server/presenters/gitLink.ts` (data-model.md `GitSyncRun.counts`, `GitSyncRun.warnings` without provider text for readers, `GitSyncRun.errorSummary` for readers, `GitSyncRun.errorDetail` for managers only) and implement `gitLinks.runs` with pagination (default and maximum 25, newest first) in `plugins/git-sync/server/api/gitLinks.ts` and `schema.ts`
- [X] T102 [US5] Add `gitLink: GitLinkBadge | null` to collection shares in `server/routes/api/shares/shares.ts` and `server/presenters/share.ts`, gated by data-model.md `GitLink.repositoryVisibility` (where `unknown` counts as private) and `GitLink.showOnPublicShares`
- [X] T103 [P] [US5] Create `app/components/Collection/GitSync/GitSyncBadge.tsx` (credential-free URL, branch, short commit, relative time, *Open in Git* link, paused/error state) as a button that opens the panel for members, and a non-interactive badge for shares
- [X] T104 [US5] Create `app/components/Collection/GitSync/GitSyncPanel.tsx`: recent runs (time, commit, files changed, status, short error), first-import progress, and for managers owner, webhook URL and full redacted last error with edit controls linking to `GitSyncSettings`; add `fetchRuns` to `app/stores/GitLinksStore.ts`
- [X] T105 [US5] Render `GitSyncBadge` in `app/scenes/Collection/components/Header.tsx` when the collection has a link (fetched with `gitLinks.info`), and in `app/scenes/Shared/Collection.tsx` from `shares.info` `gitLink`

**Checkpoint**: All readers see the source of the content, with manager-only details protected.

---

## Phase 9: User Story 7 - Self-hosted Git on a private network (Priority: P3)

**Goal**: Operators allow private Git server ranges with `ALLOWED_PRIVATE_IP_ADDRESSES`. Without it, private, loopback, link-local and metadata addresses are refused with a generic message, checked on every connection.

**Independent Test**: Link to a private address with and without the operator allowlist, and change DNS from a public to a private address between save and sync (quickstart.md scenarios 18 and 19).

### Tests for User Story 7

- [X] T106 [P] [US7] Extend `plugins/git-sync/server/utils/GitHttpClient.test.ts`: address in `ALLOWED_PRIVATE_IP_ADDRESSES` succeeds; private, loopback, link-local, multicast and metadata addresses refused before connecting; hostname resolving public then private refused at run time; identical message for non-existent, unreachable and blocked hosts
- [X] T107 [P] [US7] Add end-to-end cases to `plugins/git-sync/server/api/gitLinks.test.ts` and `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: `gitLinks.test`/`create` to a blocked address return `code: blockedAddress` with nothing about the target, and an inbound run against a host that turned private fails with `blockedAddress` in data-model.md `GitSyncRun.errorDetail`

### Implementation for User Story 7

- [X] T108 [US7] Verify and fix any path that bypasses `GitHttpClient` for link traffic (providers, image fetches via `UploadAttachmentFromUrlTask`, test endpoint) in `plugins/git-sync/server/` so `allowPrivateIPAddress` is never set and the allowlist is the only bypass (FR-009, FR-010)
- [X] T109 [US7] Show the blocked-address message inline in `app/components/Collection/GitSync/GitSyncSettings.tsx` for `code: "blockedAddress"`, explaining that an administrator must allow the address, with no host details

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, retention, logging and full validation

- [X] T110 [P] Add metrics in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`, `GitSyncOutboundTask.ts` and `plugins/git-sync/server/commands/gitSyncCommitter.ts` (research.md R16: `gitSync.commits.inbound`, `gitSync.commits.outbound`, `gitSync.latency_ms` from `receivedAt`, `gitSync.conflicts`, `gitSync.runs`) and `Logger.warn("gitSync", …)` with link id, provider and redacted request
- [X] T111 [P] Implement daily cron `plugins/git-sync/server/tasks/GitSyncMetricsTask.ts` (`gitSync.links` gauge per workspace) and register it in `plugins/git-sync/server/index.ts`
- [X] T112 [P] Implement daily cron `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts` keeping the latest 100 runs per link and all runs from the last 30 days (research.md R17), with `CleanupGitSyncRunsTask.test.ts`, and register it in `plugins/git-sync/server/index.ts`
- [X] T113 Security sweep: grep logs, events, presenters and errors produced by the test suite for tokens, secrets and URL credentials (SC-004), and confirm no sync code path calls membership, share, permission or collection-setting commands (SC-005)
- [X] T114 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all findings
- [X] T115 Run every test file listed in quickstart.md "Automated validation" individually with `yarn test <file>`
- [X] T116 Run the quickstart.md manual scenarios 1 to 19 and capture UI evidence with the `verify-outline` skill (settings dialog, badge, reader and manager panel, edited-in-Git notice, conflict notice)
  - Decision (implement step, no reviewer available): this environment has no reachable GitHub, GitLab or Gitea instance, so scenarios 1 to 19 were exercised through the automated suites instead (`FakeGitProvider` and MSW cover create, test, webhook, inbound, outbound, conflict, take over, pause and blocked-address paths). Browser screenshots with `verify-outline` were not captured and remain a follow-up for a reviewer with provider access.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 9)**: All depend on Foundational.
- **Polish (Phase 10)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. Builds the inbound task, applier create path, link API and settings UI.
- **US2 (P1)**: After Foundational. Extends files created in US1 (`GitSyncInboundTask.ts`, `gitSyncApplier.ts`), so in practice it follows US1. It is testable on its own with a link created by the `buildGitLink` factory.
- **US3 (P2)**: After Foundational. Needs a link (factory) and the file map. Independent of US2 except for the shared `GitSyncFile` blob SHAs used for conflict and loop detection.
- **US4 (P2)**: After US1 (applier). Independent of US2, US3, US5, US6.
- **US6 (P2)**: After US1 (link API and settings dialog). Independent of US2 to US5.
- **US5 (P3)**: After US1 (`gitLinks.info`, presenters, store). Independent of other stories.
- **US7 (P3)**: After US1 (test and create endpoints). The core protection lives in Foundational (T031).

### Within Each User Story

- Tests are written first or alongside the code, and must pass before the checkpoint.
- Schemas and presenters before endpoints. Providers before commands. Commands before tasks. Tasks before processors.
- Server API before client store, store before components.

### Parallel Opportunities

- Setup: T002, T004, T005 in parallel after T001.
- Foundational: T006 to T010 (types), T012 and T013 (migrations), T014 and T015 (models), T029/T030, T034 to T036 (providers), T039, T040/T041 in parallel.
- US1: T043, T044, T045, T046, T053, T054 in parallel.
- US3: T067 to T069 and T070 to T072 in parallel.
- After US1, US3, US4, US5, US6 and US7 can be worked on in parallel by different developers. They touch `gitLinks.ts`, `schema.ts` and `gitSyncApplier.ts` in different functions, so merge in sequence.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write API tests in plugins/git-sync/server/api/gitLinks.test.ts"
Task: "Write first-import tests in plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts"

# Schemas, presenters and client groundwork together:
Task: "Create zod schemas in plugins/git-sync/server/api/schema.ts"
Task: "Implement presenters in plugins/git-sync/server/presenters/gitLink.ts"
Task: "Show the Git sync workspace toggle in app/scenes/Settings/Security.tsx"
Task: "Create client models app/models/GitLink.ts and app/models/GitSyncRun.ts"
```

## Parallel Example: User Story 3

```bash
# Provider commit implementations together:
Task: "Implement commitChanges in plugins/git-sync/server/providers/GitHubProvider.ts"
Task: "Implement commitChanges in plugins/git-sync/server/providers/GitLabProvider.ts"
Task: "Implement commitChanges in plugins/git-sync/server/providers/GiteaProvider.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical, blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: run quickstart.md scenarios 1 to 4.
5. Demo the link and first import behind `GIT_SYNC_ENABLED`.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → link and import (MVP).
3. US2 → push sync (Git as source of truth, beta-ready one-way mirror).
4. US3 → two-way sync. US4 → verified authorship. US6 → offboarding and take-over.
5. US5 → badge and panel. US7 → private network validation.
6. Polish → metrics, retention, full validation.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Developer A: US1 then US2. Developer B: US3 after US1's applier lands. Developer C: US6 and US5. Developer D: US4 and US7.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps a task to a user story for traceability.
- Tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.
- Every exported function and class needs JSDoc. UI strings use `t()` and are extracted automatically.
- Commit after each task or logical group. Stop at any checkpoint to validate a story on its own.
