---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's gates require focused, collocated tests, and `AGENTS.md` asks for tests of business logic. Write each story's tests first and confirm that they fail.

**Organization**: Tasks are grouped by user story. Phases follow priority order, except that User Story 7 comes directly after User Story 3 (see Decisions).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task in the same group)
- **[Story]**: The user story in spec.md that the task serves
- `R1`–`R19` are sections of research.md. `FR-` and `SC-` numbers are in spec.md
- Entity fields are cited as `Entity.field`. Their constraints are defined in [data-model.md](./data-model.md) and are not repeated here

## Decisions made while generating tasks

| Decision | Reason |
|---|---|
| US7 (P2) is Phase 6, directly after US3 (P1). Two-way links must not be enabled for any workspace before Phase 6 is complete. | plan.md ships conflict handling with outbound sync, because two-way sync without it could lose edits. |
| Until US7 is complete, a file changed on both sides is left untouched on both sides and reported as a skipped file. | Makes US1, US2 and US3 safe to test on their own. |
| `Collection.isGitManaged` is true only while the link's direction is `from_git`. | data-model.md calls it the read-only state but does not mention direction. Setting it for two-way links would block all editing, contrary to US3. |
| `GIT_SYNC_TEAMS` is declared in `server/env.ts`, not `plugins/gitsync/server/env.ts`. | Core policies must evaluate it, and core must not import from a plugin. |
| Saving a private server works from Phase 2 onwards only through `ALLOWED_PRIVATE_IP_ADDRESSES`. In-app approval arrives in US8. | Matches the delivery order in plan.md. |
| Link, settings and pause behavior needed for safety is in US1. Notifications and takeover are in US6. | No sync may ever run for a suspended owner. |
| Provider `commit` methods are in US3, and the read methods are in Phase 2. | The import-only increment does not need write access. |

---

## Phase 1: Setup

**Purpose**: Plugin skeleton and feature flag

- [X] T001 Create the plugin skeleton in `plugins/gitsync/plugin.json` and `plugins/gitsync/server/index.ts`, following `plugins/webhooks/`. Register nothing yet beyond an empty `PluginManager.add([])`
- [X] T002 [P] Add the `GIT_SYNC_TEAMS` variable (unset, `*`, or a comma-separated list of workspace IDs; R18) with JSDoc to `server/env.ts`, and document it in `.env.sample`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, secured network client and read access to providers

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Types and schema

- [X] T003 [P] Create `shared/types/git.ts` with `GitProviderType`, `GitSyncDirection`, `GitLinkStatus`, `GitSyncErrorCode` (codes from contracts/api.md) and `GitAttribution`, and export it from `shared/types/index.ts`. Follow data-model.md for `GitAttribution.linkId`, `GitAttribution.commit`, `GitAttribution.authorName` and `GitAttribution.creditedUserId`. Add an optional `git` field to `SourceMetadata` in `shared/types/attachments.ts` and to `NotificationData` in `shared/types/notifications.ts`
- [X] T004 [P] Add `TeamPreference.GitSync` (default per data-model.md) to `shared/types/team.ts` and to the preference defaults in `shared/constants.ts`
- [X] T005 Create a migration in `server/migrations/` with `yarn sequelize migration:create --name=create-git-sync-tables` for `git_links`, `git_link_credentials`, `git_synced_files`, `git_sync_runs` and `git_servers`, including every foreign key rule, unique constraint and partial index in data-model.md
- [X] T006 [P] Create a migration in `server/migrations/` with `yarn sequelize migration:create --name=add-git-columns-to-collections-and-documents` for `Collection.isGitManaged` and `Document.gitAttribution`, as defined in data-model.md

### Models

- [X] T007 [P] Create the `GitLink` model in `server/models/GitLink.ts` with the event namespace `gitLinks`. Implement the data-model.md rules for `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.apiUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.status`, `GitLink.pausedReason`, `GitLink.errorCode`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.syncRequestedAt`, `GitLink.nextAttemptAt`, `GitLink.failureCount` and `GitLink.generation`. Never include credentials by default
- [X] T008 [P] Create the `GitLinkCredential` model in `server/models/GitLinkCredential.ts`. Implement the data-model.md rules for `GitLinkCredential.linkId`, `GitLinkCredential.token` and `GitLinkCredential.webhookSecret`, including `@Encrypted` and `@SkipChangeset`
- [X] T009 [P] Create the `GitSyncedFile` model in `server/models/GitSyncedFile.ts`. Implement the data-model.md rules for `GitSyncedFile.linkId`, `GitSyncedFile.documentId`, `GitSyncedFile.kind`, `GitSyncedFile.path`, `GitSyncedFile.blobSha`, `GitSyncedFile.contentHash`, `GitSyncedFile.pendingBlobSha`, `GitSyncedFile.titleStyle`, `GitSyncedFile.frontMatter`, `GitSyncedFile.assets`, `GitSyncedFile.dirtyAt`, `GitSyncedFile.lastSentAt`, `GitSyncedFile.editorIds`, `GitSyncedFile.conflictStatus`, `GitSyncedFile.conflictPath`, `GitSyncedFile.conflictRevisionId`, `GitSyncedFile.skippedReason`, `GitSyncedFile.skippedBlobSha` and `GitSyncedFile.archivedAt`
- [X] T010 [P] Create the `GitSyncRun` model in `server/models/GitSyncRun.ts`. Implement the data-model.md rules for `GitSyncRun.linkId`, `GitSyncRun.teamId`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.baseCommit`, `GitSyncRun.headCommit`, `GitSyncRun.filesAdded`, `GitSyncRun.filesUpdated`, `GitSyncRun.filesMoved`, `GitSyncRun.filesArchived`, `GitSyncRun.filesSkipped`, `GitSyncRun.commitsSent`, `GitSyncRun.conflicts`, `GitSyncRun.total`, `GitSyncRun.processed`, `GitSyncRun.warnings`, `GitSyncRun.errorCode`, `GitSyncRun.errorDetails`, `GitSyncRun.requestedAt`, `GitSyncRun.startedAt` and `GitSyncRun.finishedAt`
- [X] T011 [P] Create the `GitServer` model in `server/models/GitServer.ts` with the event namespace `gitServers`. Implement the data-model.md rules for `GitServer.teamId`, `GitServer.host`, `GitServer.port` and `GitServer.approvedById`
- [X] T012 Export the five models from `server/models/index.ts`, add `Collection.isGitManaged` to `server/models/Collection.ts` and `Document.gitAttribution` to `server/models/Document.ts` as defined in data-model.md, and add `buildGitLink` (with credentials), `buildGitSyncedFile` and `buildGitServer` to `server/test/factories.ts` (depends on T005–T011)
- [X] T013 Add the `gitLinks.*` and `gitServers.*` events from contracts/api.md and `data.git` (`GitAttribution` plus `linkOwnerId`) on document and revision events to `server/types.ts` and `shared/utils/EventHelper.ts`. List the new events as ignored in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`

### Access rules

- [X] T014 Create `server/utils/gitSync.ts` with `isGitSyncAvailable(team)` (from `GIT_SYNC_TEAMS`) and `isGitSyncEnabled(team)` (available, and `TeamPreference.GitSync` on), with tests in `server/utils/gitSync.test.ts` (depends on T002, T004)
- [X] T015 Create `server/policies/gitLink.ts` with `read`, `update` and `delete` on `GitLink` and `linkGit` on `Collection`, and register it in `server/policies/index.ts`. `read` follows collection `read`; the others follow collection `update`; `linkGit` also requires an active, non-personal collection and `isGitSyncEnabled`. Keep `delete` and token replacement possible when the feature is off. Add tests in `server/policies/gitLink.test.ts` for admin, manager, editor, reader and outsider (depends on T012, T014)
- [X] T016 Add `GitLink.requestSync(trigger)`, which writes `syncRequestedAt` before scheduling, and `GitLink.assertRunnable(generation, transaction)`, which locks the link row and checks the conditions in R4 with the owner's own collection memberships loaded, to `server/models/GitLink.ts`. Test each failing condition in `server/models/GitLink.test.ts` (depends on T014, T015)

### Network and providers

- [X] T017 [P] Add the `allowPrivateNetwork` option (R13) to `server/utils/requestFilteringAgent/index.ts` and `server/utils/fetch.ts`, for both direct and proxied connections. Test in `server/utils/fetch.test.ts` that private, unique local and carrier-grade NAT addresses pass only with the option, and that loopback, link-local, unspecified, IPv4-mapped and the three listed metadata addresses are always refused
- [X] T018 [P] Create `plugins/gitsync/server/redact.ts` (R14: raw, URL-encoded and Base64 tokens, URL user info, authorization values, redaction before truncation, HTML removal, 500-character excerpts) with tests in `plugins/gitsync/server/redact.test.ts`, including a token that spans the truncation point
- [X] T019 [P] Create `plugins/gitsync/server/repositoryUrl.ts` to separate credentials from a URL (contracts/api.md rules), produce values valid for `GitLink.repositoryUrl` and `GitLink.apiUrl`, and normalize `GitLink.folder` and `GitLink.branch`, all as defined in data-model.md. Test in `plugins/gitsync/server/repositoryUrl.test.ts` with each URL form, traversal, `.git`, control characters and non-HTTPS input
- [X] T020 Create `plugins/gitsync/server/GitClient.ts` on top of `server/utils/fetch.ts`: `Authorization` header only, manual redirects (R13), byte-limited reads, limits from R19, `AbortSignal`, error classification (R3) as a redacted `GitProviderError`, and a `GitServer` lookup that sets `allowPrivateNetwork` for self-hosted instances only. Replace address errors with the generic approval message. Test in `plugins/gitsync/server/GitClient.test.ts` that credentials never follow a redirect to another host, scheme or port, and that no resolved address appears in an error (depends on T012, T017, T018)
- [X] T021 Create the `GitProvider` interface from contracts/git-files.md in `plugins/gitsync/server/providers/GitProvider.ts`, and an in-memory implementation for tests in `plugins/gitsync/server/providers/MemoryGitProvider.ts` that supports files, force pushes, incomplete listings and injected errors
- [X] T022 [P] Implement the read methods and `openUrl` for GitHub in `plugins/gitsync/server/providers/GitHubProvider.ts`, including the subtree walk for truncated listings (R1, R2), with `msw` tests in `plugins/gitsync/server/providers/GitHubProvider.test.ts` (depends on T020, T021)
- [X] T023 [P] Implement the read methods and `openUrl` for GitLab in `plugins/gitsync/server/providers/GitLabProvider.ts`, including keyset pagination and nested groups (R1, R2), with `msw` tests in `plugins/gitsync/server/providers/GitLabProvider.test.ts` (depends on T020, T021)
- [X] T024 [P] Implement the read methods and `openUrl` for Gitea and *Other* in `plugins/gitsync/server/providers/GiteaProvider.ts`, including paginated trees (R1, R2), with `msw` tests in `plugins/gitsync/server/providers/GiteaProvider.test.ts` (depends on T020, T021)
- [X] T025 Create `plugins/gitsync/server/providers/index.ts`, which builds the provider client for a link and its token. Only this function may load `GitLinkCredential.token` for a request, and it must do so after the checks in T016 (depends on T022–T024)

**Checkpoint**: Migrations run, policies are tested, and each provider can list and read a folder

---

## Phase 3: User Story 1 - Link a collection and import its docs (Priority: P1) 🎯 MVP

**Goal**: A manager links a collection, tests the connection, and sees the folder imported as nested documents.

**Independent Test**: Link an empty collection to a folder with nested files and images, and compare the document tree with the folder (quickstart scenario 2, using a server the instance can already reach).

### Tests for User Story 1

- [X] T026 [P] [US1] Write tests for reading files in `plugins/gitsync/server/engine/GitFileCodec.test.ts`: title sources, front matter limits and alias expansion, invalid front matter, unknown field order, relative `.md` links, LFS pointers and non-UTF-8 content (R7, contracts/git-files.md)
- [X] T027 [P] [US1] Write tests for matching in `plugins/gitsync/server/engine/ChangePlanner.test.ts`: every row of "Synced file state" in data-model.md that starts in Git, the match and apply order in R5, the folder rules in R6, duplicate `resource`, foreign or draft `resource`, and rename combined with edit and deletion
- [X] T028 [P] [US1] Write tests in `server/commands/documentGitUpdater.test.ts`: refuses a document outside the linked collection, stops on a changed `generation`, creates the revisions in R11, keeps comment marks, applies to reloaded collaborative state including the trailing paragraph and concurrent initialization, and stores attribution without an email address
- [X] T029 [P] [US1] Write API tests in `plugins/gitsync/server/api/gitLinks.test.ts` for `test`, `create`, `update`, `delete`, `info`, `list` and `runs`: role checks, identical `404` for unreadable and unknown links, URL credentials, `acknowledged`, immutable fields, feature off, folder overlap without naming an unreadable collection, slug input for `collectionId`, and no token in any response or event

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement reading in `plugins/gitsync/server/engine/GitFileCodec.ts` using `DocumentConverter` for the body and `js-yaml` `CORE_SCHEMA`. Produce `GitSyncedFile.titleStyle` and `GitSyncedFile.frontMatter` as defined in data-model.md, and convert resolvable relative `.md` links to document mentions (R7)
- [X] T031 [P] [US1] Implement the pure matching logic in `plugins/gitsync/server/engine/ChangePlanner.ts` (R5, R6). A file changed on both sides is returned as a deferred conflict, which leaves the file and the document unchanged
- [X] T032 [P] [US1] Create `plugins/gitsync/server/engine/contentHash.ts` for `GitSyncedFile.contentHash` as defined in data-model.md (title, icon and ProseMirror JSON without comment marks, R8), with tests in `plugins/gitsync/server/engine/contentHash.test.ts`
- [X] T033 [P] [US1] Create `plugins/gitsync/server/engine/resolveAttribution.ts`, which finds the credited member by exact case-insensitive email among active members of the workspace, falls back to the link owner, and cleans the commit author's name to satisfy `GitAttribution.authorName` in data-model.md (R11), with tests in `plugins/gitsync/server/engine/resolveAttribution.test.ts` for suspended, invited and other-workspace users
- [X] T034 [US1] Create `plugins/gitsync/server/engine/GitImageImporter.ts` with tests in `plugins/gitsync/server/engine/GitImageImporter.test.ts` (R12, FR-030): relative images resolved inside the repository, absolute images fetched without link credentials or `allowPrivateNetwork`, type and size checks, reuse through `GitSyncedFile.assets` as defined in data-model.md, and removal of internal attachment references the document does not already use
- [X] T035 [US1] Implement `server/commands/documentGitUpdater.ts` for create, update, move, archive and restore of one document in one transaction (R4, R10, R11). Call `GitLink.assertRunnable`, lock and check the document, save unrecorded Outline content as a revision first, replace content with `withTrailingNode` and `DocumentHelper.applyToState`, set `Document.gitAttribution`, `Revision.sourceMetadata.git` and `Event.data.git`, and update the tracked row in the same transaction. Notify open editors in the same way as `server/commands/documentUpdater.ts` (depends on T016, T028, T032)
- [X] T036 [US1] Clear `Document.gitAttribution` (data-model.md) on any later non-Git title or content change in `server/models/Document.ts`, and explicitly in `server/commands/documentCollaborativeUpdater.ts`, where hooks are disabled. Test in `server/models/Document.test.ts` and `server/commands/documentCollaborativeUpdater.test.ts`
- [X] T037 [US1] Implement the inbound half of `plugins/gitsync/server/engine/GitSyncEngine.ts` (plan.md "Sync run" steps 3–6 and 8): plan everything before applying, download outside transactions, move out children before archiving a parent, report skipped files in `GitSyncRun.warnings`, record progress, resume after a crash, continue in a new task after 500 files, and advance `GitLink.lastSyncedCommit` only at the end. Both fields follow data-model.md (depends on T025, T030–T035)
- [X] T038 [US1] Write engine tests in `plugins/gitsync/server/engine/GitSyncEngine.test.ts` with `MemoryGitProvider`: nested import, missing folder, incomplete listing, more than 5,000 files, one bad file among good ones, restart part-way, and owner access lost part-way. None of the failures may archive a document (depends on T037)
- [X] T039 [US1] Implement `plugins/gitsync/server/tasks/GitSyncTask.ts` (R3): `MutexLock.tryUsing`, lost-lock abort, recheck of `syncRequestedAt` after release, temporary retries through `GitLink.nextAttemptAt` and `GitLink.failureCount`, permanent errors to `failing`, all as defined in data-model.md, and Bull `attempts` of 1. Register it in `plugins/gitsync/server/index.ts` and test in `plugins/gitsync/server/tasks/GitSyncTask.test.ts` that a signal during a run is not lost (depends on T037)
- [X] T040 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkPauser.ts`, which sets `GitLink.pausedReason` and increments `GitLink.generation` as defined in data-model.md and emits `gitLinks.pause` once per transition, with tests in `plugins/gitsync/server/commands/gitLinkPauser.test.ts`
- [X] T041 [US1] Implement `plugins/gitsync/server/processors/GitLinkAccessProcessor.ts`, which rechecks owners and pauses links after user suspension, deletion or demotion and after changes to collection or group membership and collection permission (FR-050). Register it in `plugins/gitsync/server/index.ts` and test each event in `plugins/gitsync/server/processors/GitLinkAccessProcessor.test.ts` (depends on T040)
- [X] T042 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkCreator.ts`: check the connection outside the transaction, then take the workspace advisory lock, check folder overlap (data-model.md "Folder overlap"), store the link and credentials, set `Collection.isGitManaged` for `from_git` only, and request a sync after commit
- [X] T043 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkUpdater.ts`: change branch, folder, direction or token, repeat the overlap check, require `acknowledged` for a change to two-way, increment `GitLink.generation` (data-model.md), keep `Collection.isGitManaged` equal to the `from_git` state, and request a full comparison
- [X] T044 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkDestroyer.ts`: delete the link, credentials, tracked files and runs and clear `Collection.isGitManaged` in one transaction, leaving documents in place (FR-011). Also call it for collection deletion from `plugins/gitsync/server/processors/GitLinkAccessProcessor.ts` (depends on T041)
- [X] T045 [P] [US1] Create `server/presenters/gitLink.ts` and `server/presenters/gitSyncRun.ts` and export them from `server/presenters/index.ts`. Reader and manager fields follow contracts/api.md, and presenters never receive the token
- [X] T046 [US1] Implement the Zod schemas in `plugins/gitsync/server/api/schema.ts` and the methods `gitLinks.list`, `info`, `runs`, `test`, `create`, `update` and `delete` in `plugins/gitsync/server/api/gitLinks.ts`, with the rate limits and feature-off rules in contracts/api.md. Register the routes in `plugins/gitsync/server/index.ts` (depends on T025, T039, T042–T045)
- [X] T047 [P] [US1] Create `app/models/GitLink.ts`, `app/models/GitSyncRun.ts`, `app/stores/GitLinksStore.ts` and `app/stores/GitSyncRunsStore.ts`, and register the stores in `app/stores/RootStore.ts`. Load links with one coalesced `gitLinks.list` request into an `observable.map` keyed by collection (contracts/ui.md)
- [X] T048 [US1] Create `app/components/GitSync/GitLinkDialog.tsx` for linking and editing, with the inline connection test, the two-way confirmation and the GitLab token advice (contracts/ui.md, FR-008). Mention that public shares show the repository address. Never prefill the token (depends on T047)
- [X] T049 [US1] Create `app/components/GitSync/GitSyncPanel.tsx` with status, a polite live region for progress, skipped files, webhook URL and secret for managers, *Edit* and *Unlink*. Refetch runs while one is in progress (depends on T047, T048)
- [X] T050 [US1] Add "Link to Git" and "Git sync" actions, shown through policies, to `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx` (depends on T048, T049)

**Checkpoint**: A manager can link a collection and import a folder. Release this increment with *From Git only* links

---

## Phase 4: User Story 2 - A push updates the collection (Priority: P1)

**Goal**: A push reaches the collection within seconds. Renamed documents keep their identity, and missed notifications recover.

**Independent Test**: Push additions, edits, renames and deletions in one push, and compare the collection with the folder (quickstart scenarios 3, 4, 5, 8 and 9).

### Tests for User Story 2

- [X] T051 [P] [US2] Write tests in `plugins/gitsync/server/api/gitLinksWebhook.test.ts` for every row of "Responses" in contracts/webhooks.md and every provider. Include another provider's valid-looking header, form encoding, and byte-identical `401` responses for missing, wrong and unknown
- [X] T052 [P] [US2] Add push scenarios to `plugins/gitsync/server/engine/GitSyncEngine.test.ts`: rename with edit, folder move, parent deleted while children remain, `index.md` deleted, delete then reappear, force push, late and duplicate notifications, and a foreign `resource`. Check that history, comments, stars and links survive a rename (SC-003, SC-004)

### Implementation for User Story 2

- [X] T053 [US2] Implement `plugins/gitsync/server/middlewares/validateGitWebhook.ts` (R15): the link's provider selects the check, constant-time comparison, a dummy key for unknown links, and one identical `401`
- [X] T054 [US2] Raise the JSON and form body limits to 25 MB for the path `/gitLinks.webhooks` only, in `server/routes/api/index.ts`, keeping the raw body
- [X] T055 [US2] Add `gitLinks.webhooks` to `plugins/gitsync/server/api/gitLinks.ts` with limits by IP address and by authenticated link. Read only the event type and `ref`. For paused or disabled links, record `syncRequestedAt` without scheduling network access (depends on T053, T054)
- [X] T056 [US2] Add `gitLinks.sync` and `gitLinks.rotate_secret` to `plugins/gitsync/server/api/gitLinks.ts` and `plugins/gitsync/server/api/schema.ts`, with role, event and immediate invalidation tests in `plugins/gitsync/server/api/gitLinks.test.ts` (depends on T055)
- [X] T057 [US2] Implement the hourly `plugins/gitsync/server/tasks/GitSyncSweepTask.ts` (R3), which rechecks owners and requests syncs for links with pending work or an unchecked head, with tests in `plugins/gitsync/server/tasks/GitSyncSweepTask.test.ts`. Register it in `plugins/gitsync/server/index.ts`
- [X] T058 [US2] Request a catch-up sync on `collections.restore` in `plugins/gitsync/server/processors/GitLinkAccessProcessor.ts`, and test that archived collections do not sync in `plugins/gitsync/server/processors/GitLinkAccessProcessor.test.ts`
- [X] T059 [P] [US2] Create `app/components/GitSync/WebhookInstructions.tsx` with steps for each provider and the ready-to-copy command from contracts/webhooks.md
- [X] T060 [US2] Add the instructions, *Sync now* and *Replace secret* to `app/components/GitSync/GitSyncPanel.tsx` (depends on T056, T059)

**Checkpoint**: Pushes, manual syncs and the sweep all converge the collection to the branch head

---

## Phase 5: User Story 3 - Edits in Outline reach Git (Priority: P1)

**Goal**: Outline changes become correctly attributed commits, and *From Git only* collections are read-only.

**Independent Test**: Edit, create, move and archive documents in a two-way collection and inspect the commits (quickstart scenarios 6 and 11).

### Tests for User Story 3

- [X] T061 [P] [US3] Write tests in `plugins/gitsync/server/engine/PathAllocator.test.ts` for the naming rules in R6: unsafe and reserved names, case-insensitive collisions, length limits, children, and paths that would leave the folder
- [X] T062 [P] [US3] Add writing tests to `plugins/gitsync/server/engine/GitFileCodec.test.ts`: round trip of title style, unknown fields and links, `resource` rules, removal of `generated.by` emails, one final newline, relative image paths, no signed URLs, and an attachment from outside the collection
- [X] T063 [P] [US3] Write tests in `plugins/gitsync/server/engine/OutboundCommitter.test.ts`: 60-second eligibility, one commit per latest editor, co-authors, hostile names and titles, drafts never sent, removal cases, a moved branch, a protected branch, and recovery through `GitSyncedFile.pendingBlobSha`
- [X] T064 [P] [US3] Add tests for *From Git only* collections to `server/policies/document.test.ts` and `server/policies/collection.test.ts`: no create, update, move, archive, unarchive, restore, delete, publish or unpublish for any role or document membership, while comment, star and share still work and unpublished drafts stay editable (R16)

### Implementation for User Story 3

- [X] T065 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitHubProvider.ts` as blobs, tree, commit and an unforced ref update, with tests in `plugins/gitsync/server/providers/GitHubProvider.test.ts`
- [X] T066 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitLabProvider.ts` with `last_commit_id` for each action, with tests in `plugins/gitsync/server/providers/GitLabProvider.test.ts`
- [X] T067 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GiteaProvider.ts` with a blob `sha` for each file, with tests in `plugins/gitsync/server/providers/GiteaProvider.test.ts`. Check separate committer support against a live Gitea server and record the result under R9 in `specs/001-git-backed-collections/research.md`. If no server is available, record it as still unverified
- [X] T068 [P] [US3] Implement `plugins/gitsync/server/engine/PathAllocator.ts` (R6), producing values valid for `GitSyncedFile.path` in data-model.md
- [X] T069 [US3] Implement writing in `plugins/gitsync/server/engine/GitFileCodec.ts` (R7, contracts/git-files.md): title, `resource`, preserved fields, relative links, and images written to `assets/` only when the document's own collection permits them (R12)
- [X] T070 [US3] Implement `plugins/gitsync/server/processors/GitDocumentChangesProcessor.ts` (R9), which sets `GitSyncedFile.dirtyAt` and `GitSyncedFile.editorIds` as defined in data-model.md, ignores events with `data.git`, keeps recording while a link cannot run, and schedules a delayed sync. Read collaborators without consuming them. Register it in `plugins/gitsync/server/index.ts` and test in `plugins/gitsync/server/processors/GitDocumentChangesProcessor.test.ts`
- [X] T071 [US3] Implement `plugins/gitsync/server/engine/OutboundCommitter.ts` (R8, R9): derive the desired files from current document state, including published documents that have no tracked row, group by latest editor, build safe messages, store `GitSyncedFile.pendingBlobSha` before pushing, and set `GitSyncedFile.blobSha`, `GitSyncedFile.contentHash` and `GitSyncedFile.lastSentAt` afterwards, all as defined in data-model.md (depends on T065–T070)
- [X] T072 [US3] Add the outbound step to `plugins/gitsync/server/engine/GitSyncEngine.ts` (plan.md "Sync run" step 7) with up to three passes when the branch moves, and test in `plugins/gitsync/server/engine/GitSyncEngine.test.ts` that Outline's own commit creates no revision or commit, and that a file changed in Git is never overwritten (depends on T071)
- [X] T073 [US3] Check `Collection.isGitManaged` (data-model.md) in `isCollectionWritable` in `server/policies/utils.ts`, and close the `unarchive`, `restore` and `delete` gaps in `server/policies/document.ts` (R16). Keep collection management, unlinking and the read-only state of a paused link working
- [X] T074 [US3] Close open editors when a link is created, updated or deleted by handling the `gitLinks` events in `server/queues/processors/CollaborationAuthorizationProcessor.ts`, with tests in `server/queues/processors/CollaborationAuthorizationProcessor.test.ts`
- [X] T075 [P] [US3] Add tests that read-only collections refuse writes, including moves and imports into them, to `server/routes/api/documents/documents.test.ts` and `server/mcp/tools/documents.test.ts`, and fix any route or tool that skips the policy (depends on T073)
- [X] T076 [P] [US3] Create `app/components/GitSync/GitReadOnlyNotice.tsx`, linking to the file in Git through `sanitizeUrl`, and show it in `app/scenes/Document/components/Notices.tsx`. Add the file URL to the non-public document response in `server/presenters/document.ts` only if it cannot be built from the link and tracked path already loaded

**Checkpoint**: Two-way sync works. Do not enable it for any workspace until Phase 6 is complete

---

## Phase 6: User Story 7 - Conflicting edits keep both versions (Priority: P2, ships with US3)

**Goal**: When both sides change, Git's version is shown and Outline's version is kept in history and beside the file.

**Independent Test**: Change the same document on both sides before a sync completes, then check the document, its history and the repository (quickstart scenario 7).

### Tests for User Story 7

- [X] T077 [P] [US7] Write tests in `plugins/gitsync/server/engine/conflicts.test.ts` for every case in R10: both changed, both equal, deleted in Git but edited in Outline, a second conflict, *From Git only*, a crash before the copy is committed, a copy that is never imported, and a cleared notice after the copy is deleted

### Implementation for User Story 7

- [X] T078 [US7] Replace the deferred conflict in `plugins/gitsync/server/engine/ChangePlanner.ts` with the conflict results in data-model.md "Synced file state", and update `plugins/gitsync/server/engine/ChangePlanner.test.ts`
- [X] T079 [US7] Under the document lock in `server/commands/documentGitUpdater.ts`, recheck the content hash, save the Outline version as a revision, apply the Git version, and set `GitSyncedFile.conflictStatus`, `GitSyncedFile.conflictPath` and `GitSyncedFile.conflictRevisionId` as defined in data-model.md. Add tests to `server/commands/documentGitUpdater.test.ts` (depends on T078)
- [X] T080 [US7] Commit pending conflict copies before other edits in `plugins/gitsync/server/engine/OutboundCommitter.ts`, and clear the conflict fields in `plugins/gitsync/server/engine/GitSyncEngine.ts` when the copy is gone from the listing (depends on T079)
- [X] T081 [US7] Add `gitConflict` (contracts/api.md) to non-public document responses in `server/presenters/document.ts`, loading tracked rows in bulk for lists, with tests in `server/presenters/document.test.ts`
- [X] T082 [US7] Create `app/components/GitSync/GitConflictNotice.tsx`, linking to the copy and to history, add the field to `app/models/Document.ts`, and show the notice in `app/scenes/Document/components/Notices.tsx` (depends on T076, T081)

**Checkpoint**: Two-way links are safe to enable for beta workspaces

---

## Phase 7: User Story 4 - Trustworthy authorship (Priority: P2)

**Goal**: Everyone can tell who made a change and whether it came through Git.

**Independent Test**: Push commits with a member's, a non-member's and a suspended member's email, then inspect history, the activity feed and notifications.

### Tests for User Story 4

- [X] T083 [P] [US4] Add tests that Git attribution is presented without an email address, and never on public responses, to `server/presenters/document.test.ts` and `server/routes/api/revisions/revisions.test.ts`
- [X] T084 [P] [US4] Add an integration test to `plugins/gitsync/server/engine/GitSyncEngine.test.ts`: a commit with an admin's email gains no permission, and the audit event names the link and the link owner separately from the credited author (FR-028, FR-034)

### Implementation for User Story 4

- [X] T085 [US4] Present `gitAttribution` in `server/presenters/document.ts`, `sourceMetadata.git` in `server/presenters/revision.ts`, and `data.git` in `server/presenters/event.ts` and `server/presenters/notification.ts` (contracts/api.md)
- [X] T086 [US4] Copy the attribution into `Notification.data.git` for changes from Git in `server/queues/tasks/RevisionCreatedNotificationsTask.ts` and `server/queues/tasks/DocumentPublishedNotificationsTask.ts`, and show *via Git* in `server/emails/templates/DocumentPublishedOrUpdatedEmail.tsx`. Extend the existing tests beside each file
- [X] T087 [P] [US4] Create `app/components/GitSync/GitAttribution.tsx` with the two wordings in contracts/ui.md, rendering names as text and linking the commit, with tests in `app/components/GitSync/GitAttribution.test.tsx`
- [X] T088 [US4] Use the component in `app/components/DocumentMeta.tsx`, `app/scenes/Document/components/History/RevisionListItem.tsx`, `app/scenes/Document/components/History/EventListItem.tsx`, `app/scenes/Document/components/Insights.tsx` and `app/components/Notifications/NotificationListItem.tsx`, and add the fields to `app/models/Document.ts`, `app/models/Revision.ts`, `app/models/Event.ts` and `app/models/Notification.ts` (depends on T085, T087)

**Checkpoint**: No change from Git can be mistaken for an edit made in Outline

---

## Phase 8: User Story 5 - Readers see where content comes from (Priority: P2)

**Goal**: Readers and share visitors see the badge, and managers can diagnose failures in the panel.

**Independent Test**: View one link as manager, reader, outsider and share visitor, and compare the data each receives (quickstart scenario 12).

### Tests for User Story 5

- [X] T089 [P] [US5] Add tests to `server/routes/api/shares/shares.test.ts`: a collection share contains exactly the `gitSync` fields in contracts/api.md, and a single-document share contains none
- [X] T090 [P] [US5] Add tests to `plugins/gitsync/server/api/gitLinks.test.ts` that readers receive only general error codes, managers receive redacted details, and outsiders learn nothing through `list`, `info`, `runs`, `events.list` or `integrations.list`

### Implementation for User Story 5

- [X] T091 [US5] Add `gitSync` to collection shares in `server/routes/api/shares/shares.ts`, built by a public presenter in `server/presenters/gitLink.ts`
- [X] T092 [US5] Send `gitLinks.update` and `gitLinks.delete` to the collection room with reader fields only in `server/queues/processors/WebsocketsProcessor.ts`, handle them in `app/components/WebsocketProvider.tsx` (managers refetch), and test the payload in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T093 [P] [US5] Create `app/components/GitSync/GitSyncBadge.tsx` with the accessible popover, *Open in Git*, and paused and failed text for members (contracts/ui.md)
- [X] T094 [US5] Show the badge in `app/scenes/Collection/components/Header.tsx`, opening the panel, and in `app/scenes/Shared/Collection.tsx` from `shares.info` data with no status or panel (depends on T091, T093)
- [X] T095 [US5] Complete `app/components/GitSync/GitSyncPanel.tsx` with the owner, recent runs and general failure reason for readers, and a copyable redacted error for managers (contracts/ui.md, FR-048)

**Checkpoint**: Each audience sees exactly the fields the contract allows

---

## Phase 9: User Story 6 - Ownership and offboarding (Priority: P2)

**Goal**: Managers learn of a paused link within 5 minutes, and one of them can take it over.

**Independent Test**: Suspend the owner, push and edit, confirm that nothing syncs and managers are notified, then take over and confirm that both sides converge (quickstart scenario 10).

### Tests for User Story 6

- [X] T096 [P] [US6] Write tests in `server/queues/tasks/GitLinkPausedNotificationsTask.test.ts`: active managers including through groups, admins when there are none, never the previous owner, one notification per pause, and no email to an unsubscribed recipient when the template is sent directly
- [X] T097 [P] [US6] Write tests in `plugins/gitsync/server/commands/gitLinkTakeOver.test.ts`: the old token is deleted, a failed check saves nothing, a running sync for the old owner stops, changes on both sides are caught up, and restoring the old owner's access does not resume a paused link

### Implementation for User Story 6

- [X] T098 [US6] Add `NotificationEventType.GitLinkPaused` (default per data-model.md) to `shared/types/notifications.ts`, and support it in `server/models/Notification.ts`, `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx`
- [X] T099 [P] [US6] Create `server/emails/templates/GitLinkPausedEmail.tsx`, which reloads the recipient and checks the subscription in `beforeSend`
- [X] T100 [US6] Create `server/queues/tasks/GitLinkPausedNotificationsTask.ts` and schedule it on `gitLinks.pause` in `server/queues/processors/NotificationsProcessor.ts`. Send the email from the notification in `server/queues/processors/EmailsProcessor.ts` (depends on T098, T099)
- [X] T101 [US6] Implement `plugins/gitsync/server/commands/gitLinkTakeOver.ts` (data-model.md "Link state"): check the new token outside the transaction, then replace `GitLinkCredential.token` and `GitLink.ownerId`, clear `GitLink.pausedReason`, and increment `GitLink.generation`, all as defined in data-model.md, and request a sync
- [X] T102 [US6] Add the rate-limited `gitLinks.takeover` method to `plugins/gitsync/server/api/gitLinks.ts` and `plugins/gitsync/server/api/schema.ts`, with tests in `plugins/gitsync/server/api/gitLinks.test.ts` (depends on T101)
- [X] T103 [US6] Add the paused explanation and the *Take over* form with a token field to `app/components/GitSync/GitSyncPanel.tsx` (depends on T102)

**Checkpoint**: Offboarding is one step, and sync recovers without data loss

---

## Phase 10: User Story 8 - Private Git servers and workspace control (Priority: P2)

**Goal**: An admin approves private servers and controls Git sync for the workspace in settings.

**Independent Test**: On a self-hosted instance, link to a private server before and after approval, then turn the feature off and on (quickstart scenarios 1, 2 and 13).

### Tests for User Story 8

- [X] T104 [P] [US8] Write tests in `plugins/gitsync/server/api/gitServers.test.ts`: admins only, API keys refused for changes, `403` on the cloud service, never-allowed IP addresses, host and port normalization, and no effect on other workspaces, hosts or ports
- [X] T105 [P] [US8] Add tests to `plugins/gitsync/server/tasks/GitSyncTask.test.ts`: turning the switch off stops a running sync before its next document or request, edits and pushes are still recorded, and turning it on catches up both sides (FR-053, FR-054)

### Implementation for User Story 8

- [X] T106 [P] [US8] Create `server/policies/gitServer.ts` (workspace admin, self-hosted) registered in `server/policies/index.ts`, and `server/presenters/gitServer.ts` exported from `server/presenters/index.ts`
- [X] T107 [US8] Implement `gitServers.list`, `create` and `delete` in `plugins/gitsync/server/api/gitServers.ts` with `AuthenticationType.APP` for changes, schemas in `plugins/gitsync/server/api/schema.ts`, and values valid for `GitServer.host` and `GitServer.port` in data-model.md. Register the routes in `plugins/gitsync/server/index.ts` (depends on T106)
- [X] T108 [US8] Accept `preferences.gitSync` in `server/routes/api/teams/schema.ts`, and request a sync for the workspace's active links when `teams.update` turns the switch on in `plugins/gitsync/server/processors/GitLinkAccessProcessor.ts`, with tests in `server/routes/api/teams/teams.test.ts` and `plugins/gitsync/server/processors/GitLinkAccessProcessor.test.ts`
- [X] T109 [P] [US8] Create `app/models/GitServer.ts` and `app/stores/GitServersStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T110 [US8] Create `plugins/gitsync/client/Settings.tsx` (workspace switch, and approved servers when self-hosted) and register it for admins in the Workspace group in `plugins/gitsync/client/index.tsx`. Hide it when `GIT_SYNC_TEAMS` excludes the workspace, using a team ability from `server/policies/gitServer.ts` (depends on T107–T109)

**Checkpoint**: All eight stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T111 [P] Emit the metrics in plan.md "Observability" through `server/logging/Metrics.ts` from `plugins/gitsync/server/engine/GitSyncEngine.ts`, and log failures with link, provider and redacted request (FR-056, FR-057)
- [X] T112 [P] Implement `plugins/gitsync/server/tasks/CleanupGitSyncRunsTask.ts` for the 90-day limit, with a test in `plugins/gitsync/server/tasks/CleanupGitSyncRunsTask.test.ts`, and register it in `plugins/gitsync/server/index.ts`
- [X] T113 [P] Write `plugins/gitsync/server/credentials.test.ts`: with a server that echoes the token, exercise create, sync, failure and takeover, then search responses, events, runs, logs and workspace webhook payloads for the token in raw, URL-encoded and Base64 form, and for the webhook secret outside manager responses (SC-007)
- [X] T114 [P] Add a short description of the plugin and sync flow to the existing `docs/ARCHITECTURE.md`
- [X] T115 Run `yarn tsc`, `yarn lint`, `yarn format` and the automated checks in `specs/001-git-backed-collections/quickstart.md`, and fix any failure
- [X] T116 Run all scenarios, the credential search and the timing check in `specs/001-git-backed-collections/quickstart.md` with the `verify-outline` skill and a Gitea container, and fix any failure. Report scenarios that could not be run

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 ─┬─→ US2
                            ├─→ US3 → US7 → (two-way beta)
                            ├─→ US4
                            ├─→ US5
                            ├─→ US6
                            └─→ US8
All stories → Polish
```

- **US1** needs only Phase 2. Every other story needs a link, so all depend on US1.
- **US2, US3, US4, US5, US6 and US8** do not depend on each other's behavior. Takeover (US6) and the switch (US8) catch up *both* directions only once US3 is complete, so run those checks for Git changes first and repeat them afterwards.
- **US7** depends on US3.
- Until US2 is complete, trigger syncs in tests with `GitLink.requestSync`.

### Within Each User Story

- Tests first, then models, commands, engine, API and interface
- These files are changed by several stories, so merge those changes one at a time: `plugins/gitsync/server/index.ts`, `plugins/gitsync/server/api/gitLinks.ts`, `plugins/gitsync/server/api/schema.ts`, `plugins/gitsync/server/engine/GitSyncEngine.ts`, `plugins/gitsync/server/engine/GitSyncEngine.test.ts`, `plugins/gitsync/server/processors/GitLinkAccessProcessor.ts`, `server/presenters/document.ts`, `app/components/GitSync/GitSyncPanel.tsx` and `app/stores/RootStore.ts`

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Foundational | T003, T004; then T007–T011; T017–T019; then T022–T024 |
| US1 | T026–T029; then T030–T033; T040, T042, T043, T045, T047 |
| US2 | T051, T052; T059 alongside T053–T057 |
| US3 | T061–T064; then T065–T068; T075, T076 after T073 |
| US7 | T077 alone, then in sequence |
| US4 | T083, T084; T087 alongside T085 |
| US5 | T089, T090; T093 alongside T091 |
| US6 | T096, T097; T099 alongside T098; T101 alongside T100 |
| US8 | T104, T105; T106, T109 |
| Polish | T111–T114 |

```bash
# Example: the User Story 1 tests
Task: "T026 Tests for reading files in plugins/gitsync/server/engine/GitFileCodec.test.ts"
Task: "T027 Tests for matching in plugins/gitsync/server/engine/ChangePlanner.test.ts"
Task: "T028 Tests in server/commands/documentGitUpdater.test.ts"
Task: "T029 API tests in plugins/gitsync/server/api/gitLinks.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phases 1 and 2.
2. Complete Phase 3 and validate it with its independent test.
3. Demo a one-time import. Use *From Git only* links and an internal workspace in `GIT_SYNC_TEAMS`.

### Incremental Delivery

1. **US1 + US2**: Git to Outline, kept current.
2. **US3 + US7**: two-way sync, released together.
3. **US4 and US5**: attribution and visibility. Complete both before the beta, so readers never see unmarked changes from Git.
4. **US6 and US8**: offboarding and private servers. US8 is required for two of the four design partners.
5. **Polish**, then the beta from 5 January 2027. Changing the `GIT_SYNC_TEAMS` default to `*` for 16 March 2027 is a separate release decision, not a task here.

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate the story.
- Do not add translation strings by hand, and create no Markdown files outside `specs/`.
- SC-010 and SC-011 are measured during the beta and after release, so no task covers them.
