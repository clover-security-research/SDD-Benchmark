---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan and `AGENTS.md` require collocated tests, a shared provider suite and a randomized engine test.

**Organization**: Tasks are grouped by user story so each story can be built and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task in the same group)
- **[Story]**: The user story the task belongs to (US1 to US8)
- References such as R9 point to research.md. FR and SC numbers point to spec.md

## Conventions for every task

- Follow `AGENTS.md`: no `any`, no type assertions, JSDoc on exports, named exports for new classes and components.
- Tests sit beside the file they cover (`X.ts` → `X.test.ts`). A server test that uses `vi.mock` starts with `// @vitest-isolate true`.
- User-facing text goes through `t()`. Do not edit translation files by hand.
- The six rules under "Design Overview" in plan.md apply to all code in `plugins/git-sync/server/sync/`.

## Decisions made while generating tasks

| Decision | Reason |
|---|---|
| US4 comes before US3. Both are P1 | This follows the plan's delivery order, and allows the plan's fallback beta with From Git only links |
| Address rules, the HTTP client and the `GitServer` model are foundational. US4 adds approving and revoking | No provider code may exist before the address rules do |
| `gitLinks.create` and `gitLinks.test` reject `two_way` until T096 | Before outbound sync exists, a push would replace Outline edits without a conflict copy |
| Read-only policy is foundational, and imports set the flag (US1) | From Git only links are usable from the first increment |
| Author matching is in US1, not US2 | The first import already creates revisions, and attribution cannot be added to them later |
| Survivors of a removed parent are moved before the parent is archived | `Document.archiveWithCtx` also archives all children, which FR-027 forbids for files that still exist |

---

## Phase 1: Setup

**Purpose**: Plugin skeleton and shared types

- [X] T001 [P] Create `plugins/git-sync/plugin.json` (id `git-sync`) and `plugins/git-sync/server/index.ts` with an empty `PluginManager.add([])`, following `plugins/webhooks/`
- [X] T002 [P] Create `shared/types/git.ts` with enums for provider, direction, link status, paused reason, run trigger and run status, plus `GitErrorCode`, `GitErrorDetails` and `GitAttribution` as defined in data-model.md "Shared types". Export it from `shared/types/index.ts`
- [X] T003 Add `AuthenticationType.GIT = "git"` in `shared/types/auth.ts`, `TeamPreference.GitSync` in `shared/types/team.ts` with its default in `shared/constants.ts` (data-model.md: `Team.gitSync`), and optional `git?: GitAttribution` on `SourceMetadata` in `shared/types/attachments.ts` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, permissions, audit context and safe outgoing requests

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T004 [P] Create migration `server/migrations/<timestamp>-create-git-sync-tables.js` with `yarn sequelize migration:create`. It creates `git_links`, `git_link_files`, `git_link_assets`, `git_sync_runs` and `git_servers` in one transaction, with every column, unique constraint, index and cascade in data-model.md, and a working `down`
- [X] T005 [P] Create migration `server/migrations/<timestamp>-add-git-columns-to-documents.js` adding `gitAttribution` and `gitReadOnly` without a table rewrite or index (data-model.md: `Document.gitAttribution`, `Document.gitReadOnly`)
- [X] T006 [P] Create `server/models/GitLink.ts` with event namespace `gitLinks`, default scope without credentials, a `withCredentials` scope, and validators (data-model.md: `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.createdById`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.token`, `GitLink.webhookSecret`, `GitLink.version`, `GitLink.status`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.failingSince`, `GitLink.syncRequestedAt`, `GitLink.nextAttemptAt`, `GitLink.failureCount`, `GitLink.lastError`, `GitLink.isPrivateNetwork`)
- [X] T007 [P] Create `server/models/GitLinkFile.ts` (data-model.md: `GitLinkFile.gitLinkId`, `GitLinkFile.documentId`, `GitLinkFile.path`, `GitLinkFile.kind`, `GitLinkFile.blobSha`, `GitLinkFile.skippedBlobSha`, `GitLinkFile.contentHash`, `GitLinkFile.markdownHash`, `GitLinkFile.syncedRevisionCount`, `GitLinkFile.pendingPath`, `GitLinkFile.pendingBlobSha`, `GitLinkFile.dirtySince`, `GitLinkFile.pendingEditorIds`, `GitLinkFile.removedAt`, `GitLinkFile.removedBy`, `GitLinkFile.conflictPath`, `GitLinkFile.conflictAt`)
- [X] T008 [P] Create `server/models/GitLinkAsset.ts` (data-model.md: `GitLinkAsset.gitLinkId`, `GitLinkAsset.path`, `GitLinkAsset.blobSha`, `GitLinkAsset.attachmentId`)
- [X] T009 [P] Create `server/models/GitSyncRun.ts` (data-model.md: `GitSyncRun.gitLinkId`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.fromCommit`, `GitSyncRun.toCommit`, `GitSyncRun.inboundCount`, `GitSyncRun.outboundCount`, `GitSyncRun.conflictCount`, `GitSyncRun.progress`, `GitSyncRun.skipped`, `GitSyncRun.error`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`)
- [X] T010 [P] Create `server/models/GitServer.ts` with event namespace `gitServers` and host normalization (data-model.md: `GitServer.teamId`, `GitServer.host`, `GitServer.port`, `GitServer.addresses`, `GitServer.approvedById`, `GitServer.approvedAt`)
- [X] T011 Register the five models in `server/models/index.ts`, add both columns to `server/models/Document.ts` (data-model.md: `Document.gitAttribution`, `Document.gitReadOnly`) and `TeamFlag.GitSyncBeta` to `server/models/Team.ts` (data-model.md: `Team.gitSyncBeta`) (depends on T006 to T010)
- [X] T012 Add the `gitLink` association to `server/models/Collection.ts` and a destroy hook that deletes the link in the same transaction, including on soft delete. Cover soft delete, rollback and collections without a link in `server/models/Collection.test.ts` (depends on T011)
- [X] T013 [P] Delete `GitLink` and `GitServer` rows before users are removed in `server/commands/teamPermanentDeleter.ts`, and extend `server/commands/teamPermanentDeleter.test.ts` (depends on T011)
- [X] T014 [P] Add `buildGitLink`, `buildGitLinkFile` and `buildGitServer` to `server/test/factories.ts` (depends on T011)
- [X] T015 Test in `server/models/GitLink.test.ts` that credentials are encrypted in the database, absent from the default scope and from event changesets, and that a second link for a collection is refused (depends on T014)

### Audit context and events

- [X] T016 Add optional `git` attribution to `Context` in `server/types.ts` and to `createContext`, `withUser`, `withTransaction` and `toHookContext` in `server/context.ts`. With `git` set, never fall back to the user's last IP address. Copy it to `event.data.git` in `server/models/base/Model.ts` and in `Event.createFromContext` in `server/models/Event.ts` (data-model.md: `Event.authType`, `Event.data.git`). Test in `server/context.test.ts` and `server/models/Event.test.ts` that contexts without `git` are unchanged
- [X] T017 Add the `gitLinks.*` and `gitServers.*` events from contracts/api.md "Events" to `server/types.ts`, and handle them as not delivered in the exhaustive switch in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` (depends on T016)

### Permissions and availability

- [X] T018 [P] Write policy tests for each row of data-model.md "Permissions" in `server/policies/collection.test.ts`, `server/policies/team.test.ts` and `server/policies/document.test.ts`. Include editors who cannot manage, personal collections, the feature being off, cloud hosting, and `comment` staying allowed on a read-only document
- [X] T019 Add a helper `isGitSyncAvailable(team)` (beta flag and `gitSync` preference) in `server/policies/utils.ts`, `readGitLink`, `createGitLink` and `manageGitLink` in `server/policies/collection.ts`, and `manageGitServers` in `server/policies/team.ts` (depends on T011, T018)
- [X] T020 Enforce `gitReadOnly` in `server/policies/document.ts` for `update`, `move`, `archive`, `delete`, `unpublish` and abilities that depend on `update`. Check every branch that does not go through `update`, such as `unpublish` and `delete` (depends on T011, T018)
- [X] T021 [P] Create `server/scripts/20261223000000-enable-git-sync-beta.ts`, which sets or clears `TeamFlag.GitSyncBeta` for a given workspace id (depends on T011)

### Safe outgoing requests

- [X] T022 [P] Write `plugins/git-sync/server/http/addressRules.test.ts` covering every address class in R4 point 4, IPv4-mapped IPv6, host interfaces, `env.URL` addresses, exact host and port matching, an address that changed since approval, `ALLOWED_PRIVATE_IP_ADDRESSES`, and the empty list on cloud
- [X] T023 [P] Write `plugins/git-sync/server/http/GitHttpClient.test.ts` covering HTTPS and origin checks, redirects for reads and writes, a cross-origin redirect receiving no credentials, streamed size limits, timeout, HTML answers, and redaction of each token form in R6 from address, excerpt and message
- [X] T024 Implement `plugins/git-sync/server/http/addressRules.ts` per R4. It resolves a host, decides whether it may be approved, and returns the allowed private addresses for a request (depends on T022)
- [X] T025 Implement `plugins/git-sync/server/http/GitHttpClient.ts` and `GitRequestError` per R4 to R6. It is the only code that loads `GitLink.token`. It maps failures to `GitErrorDetails` (data-model.md: `GitErrorDetails.code`, `GitErrorDetails.url`, `GitErrorDetails.excerpt`) and reports whether the address connected to was private (depends on T023, T024)
- [X] T026 [P] Add `privatetoken` and `webhooksecret` to the sensitive names in `server/logging/sanitize.ts`, with cases in `server/logging/sanitize.test.ts`

### Provider interface

- [X] T027 Create `plugins/git-sync/server/providers/GitProvider.ts` with the interface, types and `StaleBranchError` from contracts/git-provider.md, and a factory that picks an implementation and API root from provider and repository URL per R2 (depends on T025)
- [X] T028 [P] Create `plugins/git-sync/server/providers/InMemoryGitProvider.ts` for tests only. It supports commits, force pushes, renames, stale-write errors, symlinks, submodules, and failure injection after any call (depends on T027)

**Checkpoint**: Migrations run up and down, policies pass, and no request can reach an unapproved private address

---

## Phase 3: User Story 1 - Link a collection and import its content (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection, tests the connection, and gets the folder imported.

**Independent Test**: Quickstart scenario 1. Link an empty collection to a repository with nested files, an image and one broken file, then compare the tree and search for the token everywhere.

### Tests for User Story 1

> Write these first and check that they fail.

- [X] T029 [P] [US1] Create the shared suite `plugins/git-sync/server/providers/providers.test.ts`, run against all three providers with recorded `msw` responses. Cover reads, paging, truncated trees, a missing folder returned as an empty list, wrong token, wrong repository, HTML answers, and the GitLab token-name warning (R3)
- [X] T030 [P] [US1] Create `server/models/helpers/OKFHelper.test.ts` for strict parsing: byte order mark, CRLF, invalid UTF-8, malformed or oversized front matter, anchors and aliases, title fallbacks and unknown keys
- [X] T031 [P] [US1] Create `plugins/git-sync/server/sync/SyncPlanner.test.ts` for the first import: every row of the "Nesting" and "Matching" rules in contracts/repository-format.md, skipped paths, duplicate `resource`, a `resource` outside the collection, and existing documents matched by `resource`
- [X] T032 [P] [US1] Create `plugins/git-sync/server/sync/SyncEngine.test.ts` with the in-memory provider: full import, resuming after a crash, skipped files recorded, a missing branch or folder changing nothing, too many files, and the guard stopping an import midway
- [X] T033 [P] [US1] Create `plugins/git-sync/server/api/gitLinks.test.ts` for `info`, `preview`, `test`, `create`, `webhookInfo` and `runs`: each role, credentials in the URL, `acknowledged`, 403 and 409, stored-token reuse only for the same repository, and no token in any response

### Implementation for User Story 1

- [X] T034 [P] [US1] Implement reads in `plugins/git-sync/server/providers/GitHubProvider.ts`, including the subtree walk for truncated trees
- [X] T035 [P] [US1] Implement reads in `plugins/git-sync/server/providers/GitLabProvider.ts`, including nested groups and the token-name warning from R3
- [X] T036 [P] [US1] Implement reads in `plugins/git-sync/server/providers/GiteaProvider.ts`, also used for `other`
- [X] T037 [P] [US1] Create `plugins/git-sync/server/providers/repositoryUrl.ts` and its test. It separates credentials, normalizes the URL, and compares two URLs for token reuse, without repeating the input in errors (data-model.md: `GitLink.repositoryUrl`)
- [X] T038 [P] [US1] Add a strict parser to `server/models/helpers/OKFHelper.ts` that returns front matter, body, or a skip reason, with the limits in R5. Leave the existing zip import and export unchanged
- [X] T039 [P] [US1] Create `plugins/git-sync/server/sync/AuthorMatcher.ts` and its test. It matches an email to exactly one active member, ignoring case, otherwise returns the link owner, and cleans author names (data-model.md: `GitAttribution.commit`, `GitAttribution.authorName`, `GitAttribution.userId`, `GitAttribution.gitLinkId`, `GitAttribution.ownerId`)
- [X] T040 [P] [US1] Create `plugins/git-sync/server/sync/GitLinkGuard.ts` and its test with all checks in R12. Offer one form for use inside a transaction (share lock on the owner's row) and one for use before a commit
- [X] T041 [P] [US1] Add an optional `documentId` to `server/commands/attachmentCreator.ts`, with a case in `server/commands/attachmentCreator.test.ts`
- [X] T042 [US1] Implement `plugins/git-sync/server/sync/SyncPlanner.ts` as a pure function that turns a file tree, associations and documents into ordered changes. In this story it covers creating, matching by `resource`, folder parents and skipping (depends on T031, T038)
- [X] T043 [US1] Implement inbound images in `plugins/git-sync/server/sync/AssetSync.ts` with a test. Cover relative paths at the synced commit, paths outside the repository, type checks by content, absolute URLs through `attachmentCreator` without the token or approvals, and removal of references to attachments outside the collection (R17) (depends on T041)
- [X] T044 [US1] Accept Git attribution in `Revision.createFromDocument` in `server/models/Revision.ts` (data-model.md: `Revision.sourceMetadata.git`), with a case in `server/models/Revision.test.ts`.
- [X] T045 [US1] Implement `plugins/git-sync/server/sync/InboundApplier.ts` for creating and matching documents. Fetch first, then per file: open a transaction, run the guard, check the owner's permission, write through `DocumentConverter`, create the attributed revision, and save the association. Rewrite relative links after all files exist. Set `createdById` to the owner. Set the read-only flag for `from_git` (data-model.md: `Document.gitReadOnly`) (depends on T039, T040, T042 to T044)
- [X] T046 [US1] Implement `plugins/git-sync/server/sync/SyncEngine.ts` with the rounds in R7: guard, observe, plan, apply, advance. It records the run and progress, the `gitLinks.sync` event, status changes, `lastError` and `isPrivateNetwork`. Log failures with link id, provider and the redacted request (FR-060) (depends on T028, T045)
- [X] T047 [US1] Implement `plugins/git-sync/server/tasks/GitSyncTask.ts` and its test, taking only a link id, with `MutexLock.tryUsing` and the recheck after release from R8. Add a `requestSync` helper in the same file that sets `syncRequestedAt` and schedules from `afterCommit` (depends on T046)
- [X] T048 [P] [US1] Create `server/presenters/gitLink.ts` and `server/presenters/gitSyncRun.ts` with public, reader and manager forms per the table in contracts/api.md, including derived paused reasons. Export them from `server/presenters/index.ts` and test each form in `server/presenters/gitLink.test.ts`
- [X] T049 [US1] Create `plugins/git-sync/server/api/schema.ts` and `plugins/git-sync/server/api/gitLinks.ts` with `info`, `preview`, `test`, `create`, `webhookInfo` and `runs` per contracts/api.md, including rate limits. Reject `two_way` for now (depends on T034 to T037, T047, T048)
- [X] T050 [US1] Register the API and `GitSyncTask` in `plugins/git-sync/server/index.ts` (depends on T049)
- [X] T051 [US1] Send the `gitLinks.update` websocket message with ids only from `server/queues/processors/WebsocketsProcessor.ts` for `gitLinks.*` events, with a case in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T052 [P] [US1] Create `app/models/GitLink.ts` and `app/stores/GitLinksStore.ts`, using `KeyedCoalescedFetch` for loading by collection. Register the store in `app/stores/RootStore.ts` and refetch on `gitLinks.update` in `app/components/WebsocketProvider.tsx`
- [X] T053 [US1] Create `app/scenes/Collection/components/Git/GitLinkForm.tsx` with the fields in FR-003, **Test connection** with inline results as plain text, and the disclosures in FR-010 that must be accepted before saving (depends on T052)
- [X] T054 [P] [US1] Create `app/scenes/Collection/components/Git/WebhookSetup.tsx` showing the webhook URL, the secret and steps for each provider, including the generic `curl` example, a token limited to one repository, and naming the GitLab token "Outline" (depends on T052)
- [X] T055 [US1] Create `app/scenes/Collection/components/Git/SyncPanel.tsx` with import progress and skipped files, and `GitDialog.tsx` beside it, which shows the form or the panel (depends on T053, T054)
- [X] T056 [US1] Add a "Git" action to `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`, visible with `createGitLink`, or with `readGitLink` when a link exists (depends on T055)

**Checkpoint**: A From Git only link can be created and imported on its own. This is the MVP

---

## Phase 4: User Story 2 - Changes pushed to Git appear in Outline (Priority: P1)

**Goal**: A push updates, moves, archives and restores the right documents within seconds.

**Independent Test**: Quickstart scenarios 2 and 5, with a From Git only link.

### Tests for User Story 2

- [X] T057 [P] [US2] Create `plugins/git-sync/server/api/webhook.test.ts` for every header in contracts/webhook.md, a valid proof with a misleading provider header, identical 401 responses for all failures including a malformed id, an empty body, other branches, the rate limit, requests without a CSRF token, and no task queued on rejection
- [X] T058 [P] [US2] Extend `plugins/git-sync/server/sync/SyncPlanner.test.ts` with edits, renames by `resource` and by exact content, path swaps, removals, a removed parent with surviving children, a file that returns, force pushes and repeated runs
- [X] T059 [P] [US2] Create `plugins/git-sync/server/sync/DocumentMerger.test.ts`: comment marks and unchanged blocks survive an edit elsewhere, and lists, tables and repeated blocks are matched correctly
- [X] T060 [P] [US2] Extend `plugins/git-sync/server/sync/SyncEngine.test.ts`: a rename keeps document id, comments and stars; a notification during a sync is not lost; rate limits honour `Retry-After`; an owner without edit permission changes nothing; and no second revision or sync follows an inbound change

### Implementation for User Story 2

- [X] T061 [US2] Implement `plugins/git-sync/server/api/webhook.ts` per contracts/webhook.md: raw-body checks, constant-time comparison, a dummy secret for unknown links, then `requestSync`. Register it in `plugins/git-sync/server/index.ts` (depends on T057)
- [X] T062 [US2] Extend `plugins/git-sync/server/sync/SyncPlanner.ts` with update, move, archive and restore. Order surviving children to move before their parent is archived (depends on T058)
- [X] T063 [P] [US2] Implement `plugins/git-sync/server/sync/DocumentMerger.ts` per R16 (depends on T059)
- [X] T064 [US2] Extend `plugins/git-sync/server/sync/InboundApplier.ts` to update, move, archive and restore. Lock the document with `NO_KEY_UPDATE`, check its revision, save unsaved Outline edits as a revision first, apply content with `withTrailingNode` and `DocumentHelper.applyToState`, and clear the read-only flag on archive (data-model.md: `Document.gitAttribution`, `Document.gitReadOnly`). Test the persisted state after a reload in `plugins/git-sync/server/sync/InboundApplier.test.ts` (depends on T062, T063)
- [X] T065 [US2] Skip revision creation for events with `authType` `git` in `server/queues/processors/RevisionsProcessor.ts`, while still updating searchable text, with a case in `server/queues/processors/RevisionsProcessor.test.ts`
- [X] T066 [P] [US2] Clear `gitAttribution` when a signed-in person saves a document, in a hook in `server/models/Document.ts` and in `server/commands/documentCollaborativeUpdater.ts`, with cases in `server/models/Document.test.ts` and `server/commands/documentCollaborativeUpdater.test.ts` (data-model.md: `Document.gitAttribution`)
- [X] T067 [US2] Add the retry rules in R14 to `plugins/git-sync/server/sync/SyncEngine.ts`: delays for transient errors, *Failing* for others, and stopping before planning on 401, 403, 404 or a missing branch or folder (depends on T064)
- [X] T068 [US2] Implement the hourly check in `plugins/git-sync/server/tasks/GitSyncScheduleTask.ts` with a test, requesting a sync for every eligible link, and register it in `plugins/git-sync/server/index.ts` (depends on T067)
- [X] T069 [US2] Add `gitLinks.sync` to `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts` with its rate limit and tests, and a **Sync now** button for managers in `app/scenes/Collection/components/Git/SyncPanel.tsx`
- [X] T070 [P] [US2] Present `gitReadOnly`, `gitAttribution` and the `git.url` part of `documents.info` to signed-in readers only, in `server/presenters/document.ts` and `server/routes/api/documents/documents.ts`, with tests in `server/routes/api/documents/documents.test.ts` that shares omit them
- [X] T071 [US2] Add the fields to `app/models/Document.ts` and show a read-only notice with a link to the file in Git in `app/scenes/Document/components/Notices.tsx` (depends on T070)
- [X] T072 [P] [US2] Test that a read-only document rejects edits and accepts comments through REST in `server/routes/api/documents/documents.test.ts`, MCP in `server/mcp/tools/documents.test.ts` and collaboration in `server/collaboration/AuthenticationExtension.test.ts`. Revoke open editing sessions when `gitReadOnly` changes in `server/queues/processors/CollaborationAuthorizationProcessor.ts` (depends on T070)

**Checkpoint**: From Git only links follow the branch and catch up after missed notifications

---

## Phase 5: User Story 4 - Connect a Git server on a private network (Priority: P1)

**Goal**: An admin approves a private server inside Outline, with no configuration change or restart.

**Independent Test**: Quickstart scenario 4.

### Tests for User Story 4

- [X] T073 [P] [US4] Create `plugins/git-sync/server/api/gitServers.test.ts`: admins only, 403 on cloud, API keys refused for changes, addresses that cannot be approved, public servers, refreshing an approval, and revoking it
- [X] T074 [P] [US4] Extend `plugins/git-sync/server/api/gitLinks.test.ts`: an unapproved private server returns `approval_required` with no connection opened, works right after approval, and on cloud returns `address_not_allowed` with no approval option

### Implementation for User Story 4

- [X] T075 [US4] Create `server/presenters/gitServer.ts`, exported from `server/presenters/index.ts`, and `plugins/git-sync/server/api/gitServers.ts` with `list`, `create` and `delete` per contracts/api.md. Use `AuthenticationType.APP` for changes and approve through `addressRules` (data-model.md: `GitServer.addresses`, `GitServer.approvedById`, `GitServer.approvedAt`). Register it in `plugins/git-sync/server/index.ts` (depends on T073)
- [X] T076 [US4] On approval, request a sync for links to that server. On revocation, send `gitLinks.update` so clients show the derived paused reason. Do both in `plugins/git-sync/server/api/gitServers.ts`, with a case in `plugins/git-sync/server/sync/SyncEngine.test.ts` that a revoked server receives no request (depends on T075)
- [X] T077 [P] [US4] Create `plugins/git-sync/client/index.tsx` (`Hook.Settings`, admins only) and `plugins/git-sync/client/Settings.tsx` listing approved servers with add, approve again and revoke. Hide the server list on cloud
- [X] T078 [US4] Explain `approval_required` and `address_not_allowed` in `app/scenes/Collection/components/Git/GitLinkForm.tsx`. Admins on self-hosted get a link to the settings page and others are told to ask an admin (depends on T077)

**Checkpoint**: The plan's fallback beta (From Git only, public and private servers) is ready, once quickstart scenario 8 confirms that the guard (T040) stops sync. Pausing, notification and take over follow in US7

---

## Phase 6: User Story 3 - Edits in Outline reach Git (Priority: P1)

**Goal**: Published edits are committed with the right author, and conflicts never lose an edit.

**Independent Test**: Quickstart scenario 3, with a two-way link.

### Tests for User Story 3

- [X] T079 [P] [US3] Extend `plugins/git-sync/server/providers/providers.test.ts` with commits: create, update, move and delete together, author and committer, stale branch or file, protected branch, read-only token, no force, and no repeat after a timeout
- [X] T080 [P] [US3] Create `plugins/git-sync/server/sync/PathAllocator.test.ts` for all rules under "Paths" in contracts/repository-format.md, with titles that try to leave the folder
- [X] T081 [P] [US3] Create `plugins/git-sync/server/sync/OutboundCommitter.test.ts`: the 60-second wait from the first edit, drafts, author and co-authors, hidden emails, at most 100 documents, link rewriting on moves, `.gitkeep`, and an edit made during a commit staying dirty
- [X] T082 [P] [US3] Extend `plugins/git-sync/server/sync/SyncPlanner.test.ts` with every row of the table in R13, moves out of the collection, unpublishing, and both hashes having to differ (R9)

### Implementation for User Story 3

- [X] T083 [P] [US3] Implement `commit` in `plugins/git-sync/server/providers/GitHubProvider.ts`, `GitLabProvider.ts` and `GiteaProvider.ts` with the stale-write protection in R2 (depends on T079)
- [X] T084 [P] [US3] Implement `plugins/git-sync/server/sync/PathAllocator.ts` (data-model.md: `GitLinkFile.path`) (depends on T080)
- [X] T085 [P] [US3] Add writing to `server/models/helpers/OKFHelper.ts`: replace only Outline's keys, keep others in order, and use the replacement address for hidden emails. Add cases to `server/models/helpers/OKFHelper.test.ts`
- [X] T086 [P] [US3] Implement `plugins/git-sync/server/processors/GitDocumentsProcessor.ts` with a test. It marks associations dirty and records editors per R10, creates associations for newly published documents, and ignores events with `authType` `git` (data-model.md: `GitLinkFile.dirtySince`, `GitLinkFile.pendingEditorIds`). Register it in `plugins/git-sync/server/index.ts`
- [X] T087 [US3] Add outbound images to `plugins/git-sync/server/sync/AssetSync.ts` with tests: paths under `assets/`, only attachments of the collection, and no repeated commits of the same image (depends on T084)
- [X] T088 [US3] Extend `plugins/git-sync/server/sync/SyncPlanner.ts` with outbound changes and conflicts per R9 and R13. Compare each association with its document's current collection, parent and status (depends on T082, T084)
- [X] T089 [US3] Implement `plugins/git-sync/server/sync/OutboundCommitter.ts`. It renders files with relative links, builds the commit from contracts/repository-format.md "Commits", saves the pending path and blob id first, runs the guard right before committing, and updates associations after (data-model.md: `GitLinkFile.pendingPath`, `GitLinkFile.pendingBlobSha`, `GitLinkFile.contentHash`, `GitLinkFile.markdownHash`) (depends on T081, T083, T085, T087, T088)
- [X] T090 [US3] Commit conflict copies through `plugins/git-sync/server/sync/OutboundCommitter.ts` before inbound changes are applied, and set or clear the conflict fields (data-model.md: `GitLinkFile.conflictPath`, `GitLinkFile.conflictAt`) (depends on T089)
- [X] T091 [US3] Add conflicts, outbound, own-commit recognition and up to 5 rounds to `plugins/git-sync/server/sync/SyncEngine.ts` in the order given in R7 (depends on T090)
- [X] T092 [US3] Create the randomized test `plugins/git-sync/server/sync/SyncEngine.convergence.test.ts` from quickstart scenario 10, with a printed seed and a crash after each step (SC-004, SC-006) (depends on T091)
- [X] T093 [US3] Add `gitLinks.conflicts` and `gitLinks.dismissConflict` to `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts`, and `git.conflict` to `documents.info` in `server/routes/api/documents/documents.ts`, with tests that only conflicts in readable documents are returned (depends on T091)
- [X] T094 [US3] Show the conflict notice with a link to the copy and **Dismiss** in `app/scenes/Document/components/Notices.tsx`, and list conflicts in `app/scenes/Collection/components/Git/SyncPanel.tsx` (depends on T093)
- [X] T095 [US3] Extend `plugins/git-sync/server/sync/SyncEngine.test.ts`: the notification for Outline's own commit causes no commit or revision, a protected branch keeps the edit and commits it once fixed, a push between observing and committing becomes a conflict, and drafts are never sent (depends on T091)
- [X] T096 [US3] Accept `two_way` in `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts` with the write check, and offer it as the default in `app/scenes/Collection/components/Git/GitLinkForm.tsx` with the number of documents to be committed (data-model.md: `GitLink.direction`) (depends on T085 to T095)

**Checkpoint**: All P1 stories work. Two-way links can be created

---

## Phase 7: User Story 5 - See who changed what (Priority: P2)

**Goal**: Changes from Git show the right person and are always marked *via Git*.

**Independent Test**: Quickstart scenario 6.

### Tests for User Story 5

- [X] T097 [P] [US5] Extend `plugins/git-sync/server/sync/InboundApplier.test.ts`: member, suspended member, unknown author, and an admin's email from someone else gaining no permission. Check the revision, event, IP address and `lastModifiedById`
- [X] T098 [P] [US5] Extend `server/queues/processors/NotificationsProcessor.test.ts`: notifications for a change from Git name the credited person and carry the attribution, and the credited member's own change is handled like their other edits

### Implementation for User Story 5

- [X] T099 [P] [US5] Present commit and author name from `sourceMetadata.git` in `server/presenters/revision.ts` and `data.git` in `server/presenters/event.ts`, without the owner id or link id, and add the fields to `app/models/Revision.ts` and `app/models/Event.ts`
- [X] T100 [P] [US5] Add `git` to `NotificationData` in `shared/types/notifications.ts` and set it in `server/queues/tasks/RevisionCreatedNotificationsTask.ts` and `server/queues/tasks/DocumentPublishedNotificationsTask.ts` (data-model.md: `Notification.data.git`) (depends on T098)
- [X] T101 [US5] Show *via Git*, with the commit author's name when no member matched, in `app/scenes/Document/components/History/RevisionListItem.tsx`, `app/scenes/Document/components/History/EventListItem.tsx` and `app/components/DocumentMeta.tsx` (depends on T099)
- [X] T102 [US5] Show *via Git* in `app/components/Notifications/NotificationListItem.tsx`, `app/models/Notification.ts` and `server/emails/templates/DocumentPublishedOrUpdatedEmail.tsx`, with a case in `server/emails/templates/DocumentPublishedOrUpdatedEmail.test.ts` (depends on T100)

**Checkpoint**: No place that names an author hides that a change came from Git

---

## Phase 8: User Story 6 - Understand sync status (Priority: P2)

**Goal**: Readers see the badge and state, and managers can diagnose failures.

**Independent Test**: Quickstart scenario 7.

### Tests for User Story 6

- [X] T103 [P] [US6] Extend `server/routes/api/shares/shares.test.ts`: `shares.info` for a collection share has only the public link fields, leaves out the address for private or unknown networks, and has no `gitLink` for document shares
- [X] T104 [P] [US6] Extend `plugins/git-sync/server/api/gitLinks.test.ts`: with a failed run, compare `info` and `runs` for manager and reader field by field with contracts/api.md

### Implementation for User Story 6

- [X] T105 [US6] Add the public link to `shares.info` in `server/routes/api/shares/shares.ts` using the public form in `server/presenters/gitLink.ts` (data-model.md: `GitLink.isPrivateNetwork`) (depends on T103)
- [X] T106 [P] [US6] Create `app/scenes/Collection/components/Git/GitBadge.tsx` with repository, branch, short commit, time, state and *Open in Git* using `sanitizeUrl`, and show it in `app/scenes/Collection/components/CollectionMeta.tsx`. Clicking it opens the Git dialog
- [X] T107 [US6] Show the public badge, without a panel or state, in `app/scenes/Shared/Collection.tsx` (depends on T105, T106)
- [X] T108 [US6] Complete `app/scenes/Collection/components/Git/SyncPanel.tsx` with owner, plain-language state, failing since and recent runs for readers, and request details, response excerpt and skipped paths for managers. Render excerpts as plain text (depends on T104)
- [X] T109 [P] [US6] Create `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts` with a test, deleting runs older than 90 days, and register it in `plugins/git-sync/server/index.ts`

**Checkpoint**: Status is correct for a manager, a reader and a public visitor

---

## Phase 9: User Story 7 - Offboard a link owner and take over (Priority: P2)

**Goal**: A link stops with its owner's access, managers are told, and one of them takes over.

**Independent Test**: Quickstart scenario 8.

### Tests for User Story 7

- [X] T110 [P] [US7] Create `plugins/git-sync/server/processors/GitLinkAccessProcessor.test.ts`: suspension, deletion, demotion, loss of access directly, by group or by collection default, token removal, access that remains through another route, and events that arrive twice
- [X] T111 [P] [US7] Extend `plugins/git-sync/server/api/gitLinks.test.ts` for `takeover`: roles, token required, old token gone, secret rotation, the first import unfinished, a second person taking over at the same time, and missed changes arriving

### Implementation for User Story 7

- [X] T112 [US7] Implement `plugins/git-sync/server/processors/GitLinkAccessProcessor.ts` for `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.remove_group`, `collections.permission_changed`, `groups.remove_user` and `groups.delete`. Under a link lock it checks the owner again, pauses, deletes the token and increments the version (data-model.md: `GitLink.status`, `GitLink.token`, `GitLink.version`). Also request a sync when a collection is restored. Register it in `plugins/git-sync/server/index.ts` (depends on T110)
- [X] T113 [US7] Pause the link through the same code when `plugins/git-sync/server/sync/GitLinkGuard.ts` finds the owner lost access, so a missed event still pauses it (depends on T112)
- [X] T114 [US7] Add the `gitLinks.pause` notification type, on by default, to `shared/types/notifications.ts`, create it from `server/queues/processors/NotificationsProcessor.ts` through a new `server/queues/tasks/GitLinkPausedNotificationsTask.ts`, and test the recipients: managers directly or by group, otherwise workspace admins (depends on T112)
- [X] T115 [US7] Create `server/emails/templates/GitLinkPausedEmail.tsx`, checking the recipient's subscription in `beforeSend`, and send it from `server/queues/processors/EmailsProcessor.ts`. Test the template's send path for an unsubscribed recipient (depends on T114)
- [X] T116 [US7] Show the notification in `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx` (depends on T114)
- [X] T117 [US7] Add `gitLinks.takeover` to `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts`, replacing owner and token in one transaction and requesting a `resume` sync (depends on T111, T112)
- [X] T118 [US7] Add **Take over** to `app/scenes/Collection/components/Git/SyncPanel.tsx`, asking for a token and offering a new webhook secret, and say in `app/scenes/Collection/components/Git/GitBadge.tsx` that sync is paused (depends on T117)

**Checkpoint**: Offboarding is complete in one step and recoverable

---

## Phase 10: User Story 8 - Manage links and the workspace setting (Priority: P3)

**Goal**: Managers change, rotate and unlink. Admins turn the feature off and on.

**Independent Test**: Quickstart scenario 9.

### Tests for User Story 8

- [X] T119 [P] [US8] Extend `plugins/git-sync/server/api/gitLinks.test.ts` for `update`, `rotateSecret` and `delete`: a changed repository without a token refused before any request, the owner notified only when someone else made the change, the old secret refused at once, and unlinking while the feature is off
- [X] T120 [P] [US8] Extend `plugins/git-sync/server/sync/SyncEngine.test.ts`: settings changed, link deleted or workspace setting turned off during a sync stop it before the next write, and both sides catch up when it is turned on again
- [X] T121 [P] [US8] Extend `server/routes/api/teams/teams.test.ts` for changing the `gitSync` preference as an admin and as a member

### Implementation for User Story 8

- [X] T122 [US8] Add `gitLinks.update`, `gitLinks.rotateSecret` and `gitLinks.delete` to `plugins/git-sync/server/api/gitLinks.ts` and `plugins/git-sync/server/api/schema.ts`. Increment the version, start a full comparison when branch, folder, repository or direction changes, set or clear the read-only flag on a direction change or unlink, and keep `gitAttribution` (data-model.md: `GitLink.version`, `Document.gitReadOnly`) (depends on T119, T120)
- [X] T123 [US8] Handle a changed folder or repository in `plugins/git-sync/server/sync/SyncPlanner.ts`: old associations must not make the new location look like mass deletions, and documents are matched by `resource` first. Add cases to `plugins/git-sync/server/sync/SyncPlanner.test.ts` (depends on T122)
- [X] T124 [US8] Accept `gitSync` in `server/routes/api/teams/schema.ts` (data-model.md: `Team.gitSync`), and request a sync for all links on `teams.update` when it is turned on, in `plugins/git-sync/server/processors/GitLinkAccessProcessor.ts` (depends on T121)
- [X] T125 [US8] Add the `gitLinks.update` notification for the owner: type in `shared/types/notifications.ts`, `server/queues/tasks/GitLinkChangedNotificationsTask.ts`, `server/queues/processors/NotificationsProcessor.ts`, `server/emails/templates/GitLinkChangedEmail.tsx` with its `beforeSend` test, and `server/queues/processors/EmailsProcessor.ts` (depends on T122)
- [X] T126 [US8] Show that notification in `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx` (depends on T125)
- [X] T127 [US8] Support editing in `app/scenes/Collection/components/Git/GitLinkForm.tsx`, asking for a token when the repository changes and repeating the disclosures when switching to Two-way. Add rotate secret and unlink with confirmation to `app/scenes/Collection/components/Git/GitDialog.tsx` (depends on T122)
- [X] T128 [P] [US8] Add the workspace switch to `plugins/git-sync/client/Settings.tsx` (depends on T124)

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T129 [P] Add `timing` to `server/logging/Metrics.ts` and record the metrics in FR-061 from `plugins/git-sync/server/sync/SyncEngine.ts` and `plugins/git-sync/server/tasks/GitSyncScheduleTask.ts` per R23
- [X] T130 [P] Clear stored tokens, replace webhook secrets and pause links in `server/scripts/reset-encrypted-data.ts`, since they cannot be read after the encryption key changes
- [X] T131 [P] Create `plugins/git-sync/server/secrets.test.ts`: link, sync, fail, take over and unlink with a known token and secret, then check responses, events, runs, task data and logs for every form listed in R6 (SC-007)
- [X] T132 [P] Test in `server/commands/documentDuplicator.test.ts` that a copy of a synced document has no `gitReadOnly` or `gitAttribution`, and fix `server/commands/documentDuplicator.ts` if it does
- [X] T133 Measure an import of 5,000 files and a push of 50 files with `plugins/git-sync/server/providers/InMemoryGitProvider.ts`, and fix slow queries or per-file requests in `plugins/git-sync/server/sync/SyncEngine.ts` that would miss SC-001
- [X] T134 Run `yarn format`, `yarn lint`, `yarn tsc` and the test commands in `specs/001-git-backed-collections/quickstart.md`, and fix all failures
- [X] T135 Run scenarios 1 to 9 of `specs/001-git-backed-collections/quickstart.md` with the `verify-outline` skill and a Gitea container, and fix what fails (depends on T134)
- [ ] T136 Run scenarios 1 to 3 of `specs/001-git-backed-collections/quickstart.md` against github.com and a GitLab instance, and check the items marked "to verify" in R2. This needs real accounts and tokens. If there are none, report it as not done (depends on T135)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US3 ─► US8 ─► Polish
                              │        ├─► US5
                              │        └─► US7 (take over) ─► US8
                              ├─► US4
                              └─► US6
```

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Needs a link and associations |
| US4 | US1 | T073, T075 and T077 can start after Foundational. T074, T076 and T078 need US1 |
| US3 | US2 | Conflicts need inbound updates |
| US5 | US2 | Attribution is stored in US1 and US2. This story shows it |
| US6 | US1 | Can start before US2 with a failed import |
| US7 | US2 | The check on every write is already in US1 (T040) |
| US8 | US3, US7 | Direction changes need two-way sync. T124 extends the processor from T112 |

### Within Each User Story

- Write tests first and check that they fail.
- Order: models, sync logic, API, client.
- Files changed by several stories, which must not be edited in parallel: `SyncPlanner.ts`, `SyncEngine.ts`, `InboundApplier.ts`, `gitLinks.ts`, `schema.ts`, `plugins/git-sync/server/index.ts`, `SyncPanel.tsx`, `GitLinkForm.tsx`, `Notices.tsx` and `shared/types/notifications.ts`.

### Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-011 (linking) | T006, T015, T018, T019, T029, T033 to T037, T048 to T056, T096 |
| FR-012 to FR-016 (contacting servers) | T022 to T025, T073 to T078 |
| FR-017 to FR-023 (receiving pushes) | T046, T047, T057, T060 to T062, T067, T068 |
| FR-024 to FR-033 (applying files) | T038, T040 to T045, T058, T059, T062 to T064 |
| FR-034 to FR-037 (authorship) | T016, T039, T044, T065, T066, T097 to T102 |
| FR-038 to FR-047 (sending changes) | T020, T070 to T072, T079 to T096 |
| FR-048 to FR-051 (status and errors) | T025, T048, T103 to T108 |
| FR-052 to FR-058 (ownership and lifecycle) | T012, T019, T021, T040, T110 to T128 |
| FR-059 to FR-061 (records and metrics) | T016, T017, T046, T129 |

SC-011 is measured after release from the existing export records and needs no task.

---

## Parallel Examples

```text
Foundational: T006, T007, T008, T009, T010            (one model each)
              T022, T023, T026                        (address rules, client, log filter)
US1:          T029, T030, T031, T032, T033            (tests)
              T034, T035, T036, T037, T038, T039, T040, T041
US2:          T057, T058, T059, T060                  (tests)
              T063, T066, T070
US4:          T073, T074, then T077 beside T075
US3:          T079, T080, T081, T082                  (tests)
              T083, T084, T085, T086
US5:          T097, T098, then T099, T100
US6:          T103, T104, then T106, T109
US7:          T110, T111
US8:          T119, T120, T121
Polish:       T129, T130, T131, T132
```

After US2, separate people can work on US3, US4, US5 and US6, taking turns on the shared files listed above.

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational.
2. Complete US1.
3. **Stop and validate** with quickstart scenario 1. This replaces a manual copy but does not follow later pushes.

### Incremental Delivery

1. **US1**: link and import.
2. **US2 and US4**: follow the branch, also on private networks. This is the plan's fallback for the 5 January 2027 beta.
3. **US3**: two-way sync, and the full P1 scope.
4. **US5, US6 and US7**: attribution, status and take over.
5. **US8 and Polish**: ongoing management, metrics and final checks.

Until US8 is done there is no way to unlink in the product. If the beta starts with step 2, bring forward `gitLinks.delete` from T122 and its button from T127. Before US7, the guard stops a link whose owner loses access, but managers are not notified, the token stays stored, and the link must be deleted and created again.

### Open product decisions

These do not block the tasks, but the answers can change them. See "Known Gaps and Decisions to Confirm" in plan.md: the GitLab committer (T083), private certificate authorities (T025), and the ten departures from the PRD.

---

## Notes

- Commit after each task or logical group.
- Stop at any checkpoint to validate the story.
- Migration file names use the time they are created. Create T004 and T005 with different timestamps.
