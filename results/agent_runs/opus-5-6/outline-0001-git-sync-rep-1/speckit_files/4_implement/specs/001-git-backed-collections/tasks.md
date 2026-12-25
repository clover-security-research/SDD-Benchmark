---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan names Vitest suites as part of the design, `quickstart.md` runs them, and `AGENTS.md` requires tests for business logic.

**Organization**: Tasks are grouped by user story. Phases follow priority, with one adjustment from the plan's delivery order: US5 comes directly after US3 because the two must ship together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files from the neighbouring [P] tasks, and no dependency on an unfinished task in the same group
- **[Story]**: The user story from `spec.md` that the task serves
- "R4" means section R4 of `research.md`. Field constraints are cited as `data-model.md` → `Entity.field` and are defined only there

## Conventions for every task

- Follow `AGENTS.md`: strict types, no `any`, JSDoc on exports, named exports for new components and classes, collocated `*.test.ts` files, no new test directories. Models, tasks and processors use the default export their folder's loader expects.
- A server test that uses `vi.mock` starts with `// @vitest-isolate true`.
- UI strings go through `t()`. Do not edit translation files.
- Never put a token, webhook secret or URL with credentials in a log, error, event, task prop or response.

## Decisions made while generating tasks

Nobody was available to confirm these. They fill gaps between the design documents and the code and change no requirement.

| Decision | Reason |
|---|---|
| Until T092, `gitSync.create`, `gitSync.update` and the form accept only `from_git`. Tests for US3 and US5 create two-way links with the factory | The plan forbids writing to Git before conflict handling exists |
| Update, unlink, manual sync and the owner-ineligible pause are built in US1 and the foundation; US6 adds takeover, prompt detection and notifications | US1 scenario 4 covers changing and removing links, and SC-009 must hold from the first release |
| Unique indexes that contain a path use `md5(path)` instead of the raw column | PostgreSQL limits a B-tree entry to about 2,700 bytes, and paths may be longer. Uniqueness is unchanged |
| Live progress uses a transient `gitSync.progress` event that is scheduled but never stored | The contract defines the `gitSync.update` socket message but no event that would trigger it during a run |
| Event names such as `gitSync.created` are set explicitly | The model hooks would otherwise emit `gitSync.create` |
| Git changes schedule `DocumentUpdateTextTask` themselves | `RevisionsProcessor` returns early when a matching revision exists, so `documents.text`, and with it search, would go stale |
| The webhook body parser gets a 5 MB `formLimit` | GitHub can send form-encoded bodies, and the parser's default form limit is far below the contract's 5 MB |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, limits and test helpers

- [X] T001 [P] Create `shared/types/gitSync.ts` with enums and interfaces for provider, direction, link state, pause reason, run trigger, run state, error kind, skipped file, `ConnectionResult` and the three audience shapes of the link in `contracts/api.md`, and export them from `shared/types/index.ts`. Take the enum values from `data-model.md` → `GitLink.provider`, `GitLink.direction`, `GitLink.state`, `GitLink.pauseReason`, `GitSyncRun.trigger`, `GitSyncRun.state` and `GitSyncRun.skipped`
- [X] T002 [P] Extend the existing shared types: `AuthenticationType.GIT` in `shared/types/auth.ts`; the optional `git` field in `shared/types/attachments.ts` per `data-model.md` → `SourceMetadata.git`; `GitSyncPaused`, `GitSyncFailing` and their defaults per `data-model.md` → `NotificationEventType.GitSyncPaused` and `NotificationEventType.GitSyncFailing`, plus `via` per `data-model.md` → `NotificationData.via`, in `shared/types/notifications.ts`; `TeamPreference.GitSync` in `shared/types/team.ts` with its default of true in `shared/constants.ts`. Fix any exhaustive `Record` or `switch` this breaks
- [X] T003 [P] Add a `GitSyncValidation` group to `shared/validations.ts` holding the limits in `contracts/git-files.md` (file size, files per run, images per file), front matter size (R9), documents per job (R14), author lookups per run (R13), commit grouping window, commit batch size and run retention, so no later task hard-codes them
- [X] T004 [P] Create `server/test/gitRepository.ts`: a helper that makes a temporary bare repository with the `git` binary, commits, renames, deletes and force-pushes files, and exposes it as an in-memory `GitProvider` for engine tests, so no test uses the network
- [X] T005 [P] Make `server/logging/sanitize.ts` also filter `webhookSecret` and `privateToken` (`accessToken` is already covered), with cases in `server/logging/sanitize.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, permissions, the guard and read access to Git

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T006 Generate a migration in `server/migrations/` with `yarn sequelize migration:create --name=create-git-sync` that creates `git_links`, `git_link_credentials`, `git_files`, `git_assets` and `git_sync_runs` and adds `documents.gitReadOnly`, in one transaction with a working `down`. Columns, foreign keys and indexes come from `data-model.md` → `GitLink`, `GitLinkCredential`, `GitFile`, `GitAsset`, `GitSyncRun` and `Document.gitReadOnly`. Build the two unique indexes that contain a path over `md5(...)` of the path, keeping the `archivedBySyncAt IS NULL` condition on the `git_files` one
- [X] T007 [P] Create `server/models/GitLink.ts` with `eventNamespace` `gitSync`, explicit past-tense event names (`created`, `updated`, `deleted`), `@SkipChangeset` on operational columns, and model validation. Constraints: `data-model.md` → `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.state`, `GitLink.pauseReason`, `GitLink.showOnShare`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedTree`, `GitLink.lastSyncedAt`, `GitLink.requestedAt`, `GitLink.nextAttemptAt`, `GitLink.failureCount`, `GitLink.failureNotifiedAt` and `GitLink.generation`. Add instance methods `pause`, `resume`, `recordFailure` and `recordSuccess` that follow the state transitions in `data-model.md`; `pause` increments `generation`, and erases the token when the reason is `owner_ineligible`
- [X] T008 [P] Create `server/models/GitLinkCredential.ts` with `@Encrypted` columns, no events and no default inclusion by any scope. Constraints: `data-model.md` → `GitLinkCredential.gitLinkId`, `GitLinkCredential.token` and `GitLinkCredential.webhookSecret`. Add static methods to generate a secret and to load credentials by link id
- [X] T009 [P] Create `server/models/GitFile.ts`. Constraints: `data-model.md` → `GitFile.gitLinkId`, `GitFile.documentId`, `GitFile.documentUrlId`, `GitFile.path`, `GitFile.kind`, `GitFile.blobSha`, `GitFile.contentHash`, `GitFile.textHash`, `GitFile.parentFileId`, `GitFile.changedAt`, `GitFile.archivedBySyncAt`, `GitFile.conflictPath`, `GitFile.conflictAt` and `GitFile.conflictDismissedAt`
- [X] T010 [P] Create `server/models/GitAsset.ts`. Constraints: `data-model.md` → `GitAsset.gitLinkId`, `GitAsset.gitFileId`, `GitAsset.attachmentId`, `GitAsset.repositoryPath`, `GitAsset.blobSha` and `GitAsset.writtenByOutline`
- [X] T011 [P] Create `server/models/GitSyncRun.ts`. Constraints: `data-model.md` → `GitSyncRun.gitLinkId`, `GitSyncRun.trigger`, `GitSyncRun.state`, `GitSyncRun.commit`, `GitSyncRun.filesTotal`, `GitSyncRun.filesProcessed`, `GitSyncRun.inboundCount`, `GitSyncRun.outboundCount`, `GitSyncRun.conflictCount`, `GitSyncRun.skippedCount`, `GitSyncRun.skipped`, `GitSyncRun.errorKind`, `GitSyncRun.error`, `GitSyncRun.startedAt` and `GitSyncRun.finishedAt`
- [X] T012 Export the new models from `server/models/index.ts`; add `gitReadOnly` to `server/models/Document.ts` per `data-model.md` → `Document.gitReadOnly`; add `TeamFlag.GitSync` and an `isGitSyncEnabled` getter (flag and preference) to `server/models/Team.ts` per `data-model.md` → `TeamPreference.GitSync` and `TeamFlag.GitSync`; delete a collection's link and credentials in the `BeforeDestroy` hook of `server/models/Collection.ts`, in the same transaction (depends on T007–T011)
- [X] T013 Add `buildGitLink` (with credentials), `buildGitFile` and `buildGitSyncRun` to `server/test/factories.ts`, and cover validation, state transitions, token erasure, the one-link-per-collection index and collection deletion in `server/models/GitLink.test.ts` (depends on T012)

### Events, context and permissions

- [X] T014 Add the `gitSync.*` events from `contracts/api.md` and the transient `gitSync.progress` event to `server/types.ts`, with `Event.data.git` on document events per `data-model.md` → `Event.data.git`; add the stored ones to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`; ignore all of them in the exhaustive switch of `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`
- [X] T015 Add optional `eventData` to `HookContextFields` and to `createContext`, `withUser`, `withTransaction` and `toHookContext` in `server/context.ts`, and merge it into `data` in `insertEvent` of `server/models/base/Model.ts`. For `AuthenticationType.GIT`, do not fall back to the user's last IP address and do not log the missing-IP warning. Cover this in `server/context.test.ts`
- [X] T016 [P] Add `readGitSync` and `manageGitSync` to `server/policies/collection.ts` and `manageGitSync` to `server/policies/team.ts` with the conditions in the abilities table of `contracts/api.md`; test admin, manager, editor, viewer, guest, personal collection, flag off and preference off in `server/policies/collection.test.ts` and `server/policies/team.test.ts` (depends on T012)

### Reading from Git

- [X] T017 [P] Create `server/git/GitSyncError.ts` with the fields in requirement 5 of `contracts/git-provider.md`, a retryable or permanent classification per kind (R22), token redaction, and a serializer that produces `data-model.md` → `GitSyncRun.error`
- [X] T018 [P] Create `server/git/repositoryUrl.ts` and `server/git/repositoryUrl.test.ts`: parse the URL, extract and remove credentials (password, else user name), reject non-HTTPS, query and fragment, strip `.git`, and validate against `data-model.md` → `GitLink.repositoryUrl`, `GitLink.branch` and `GitLink.folder`
- [X] T019 Create `server/git/GitLinkGuard.ts` and `server/git/GitLinkGuard.test.ts` per R15: `assert()` reloads the link and owner and checks `generation`, state, team flag and preference, active owner, *Manage*, and *export* for two-way links; a variant takes a transaction and locks the link row with `LOCK.NO_KEY_UPDATE` and `lock.of`. An ineligible owner pauses the link and erases the token; a missing *export* ability is a `permission` failure without a pause. Test that every condition stops the next request (depends on T017, T016)
- [X] T020 Create `server/git/providers/request.ts` and `server/git/providers/request.test.ts`, implementing every item under "Requirements for every request" in `contracts/git-provider.md` plus R5 and R6: `Authorization` only, manual redirects limited to the same origin, time and size limits enforced while reading, at most 5 requests at a time, and our own private-address message, which names `ALLOWED_PRIVATE_IP_ADDRESSES` on self-hosted installations only. Test cross-host, cross-port and subdomain redirects, private addresses, oversized and HTML responses, and that no log contains the token (depends on T019)
- [X] T021 Create `server/git/providers/GitProvider.ts` with the interface in `contracts/git-provider.md`, and `server/git/providers/index.ts` with a factory that maps `other` to the Gitea client and can be overridden in tests (depends on T020)
- [X] T022 [P] Implement `server/git/providers/GitHubProvider.ts` with `GitHubProvider.test.ts` beside it, using `msw`: the `api.github.com` constant for github.com and `/api/v3` elsewhere, the subtree walk when a tree is `truncated`, raw blobs, commits, compare and web URLs (depends on T021)
- [X] T023 [P] Implement `server/git/providers/GitLabProvider.ts` with `GitLabProvider.test.ts` beside it, using `msw`: nested groups, `Bearer` authentication, keyset pages, `compare_timeout` as incomplete, and web URLs (depends on T021)
- [X] T024 [P] Implement `server/git/providers/GiteaProvider.ts` with `GiteaProvider.test.ts` beside it, using `msw`: paged trees, absent renames, and web URLs (depends on T021)

**Checkpoint**: `yarn db:migrate`, `yarn tsc` and `yarn test server/git server/policies` pass. User story work can begin.

---

## Phase 3: User Story 1 - Link a collection and import it from Git (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a repository folder, and its Markdown files appear as nested documents with their images.

**Independent Test**: Link an empty collection to a folder with nested Markdown files and images, then compare titles, nesting, images and reported skips with the folder (quickstart scenarios 1 and 2).

### Tests for User Story 1

> Write these first and confirm that they fail.

- [X] T025 [P] [US1] Write `server/git/GitFileCodec.test.ts` for reading: title order, repeated H1, byte order mark, CRLF, invalid YAML, oversized front matter, non-UTF-8, LFS pointer, relative and root-relative links, and both content hashes, including that comment marks do not change them (R9, R10)
- [X] T026 [P] [US1] Write `server/git/GitPathMapper.test.ts` for nesting: `foo/index.md`, `foo.md` beside `foo/`, both present, generated parents, the ignored root `index.md` and conflict copies, folders without Markdown, and unsafe segments
- [X] T027 [P] [US1] Write `server/git/GitSyncPlanner.test.ts` for a first import: new files, parents before children, first-link `resource` matching, foreign, draft and deleted `resource` values, duplicate `resource` values, and run limits
- [X] T028 [P] [US1] Write `server/routes/api/gitSync/gitSync.test.ts` for `create`, `update`, `test`, `info`, `runs`, `sync` and `delete`: each ability, API-key refusal on the endpoints marked †, slugs resolving to canonical ids, credentials in the URL, token required after a URL or provider change, a second or concurrent `create`, personal collections, every `ConnectionResult` kind, `two_way` refused, and no token in any response or stored event
- [X] T029 [P] [US1] Write `server/queues/tasks/GitSyncTask.test.ts` with the helper from T004: nested import, images, skipped files, progress, continuation after the per-job limit, an unreadable branch or folder, an incomplete listing, a repeated run creating no duplicates, and the owner losing access mid-run

### Implementation for User Story 1

- [X] T030 [US1] Implement reading in `server/git/GitFileCodec.ts` per `contracts/git-files.md`: split front matter into segments, choose the title, convert through `DocumentConverter`, resolve links to reserved `urlId`s, collect image references, remove references to attachments outside the collection, and compute `contentHash` and `textHash`
- [X] T031 [P] [US1] Implement `server/git/GitPathMapper.ts`: map a listing to a document tree with generated parents, classify skipped entries by mode and type, and check path safety
- [X] T032 [US1] Implement `resource` lookup in `server/git/GitResourceResolver.ts`, with tests beside it: accept only the workspace's current or previous hosts, and only documents published in the linked collection or archived from it by this link; return the same "none" result for everything else (FR-020)
- [X] T033 [US1] Implement `server/git/GitSyncPlanner.ts` as a pure function that returns an ordered change list for the first import, using the "new" row, the matching order and the first-link rule in `data-model.md` (depends on T031, T032)
- [X] T034 [P] [US1] Add optional `documentId` to `server/commands/attachmentCreator.ts` and widen its `fetchOptions` type to carry `allowIPAddressList` (R6, R20), extending `server/commands/attachmentCreator.test.ts`
- [X] T035 [US1] Implement `server/git/GitImageImporter.ts`, with tests beside it: read relative images at the same commit, copy absolute URLs with `allowIPAddressList: []`, accept only types from `ImageHelper.detectType`, enforce the per-file, per-image and total limits while reading, record `GitAsset` rows, and on failure keep the original address and report it (depends on T034, T030)
- [X] T036 [US1] Implement creation in `server/git/GitInboundApplier.ts`: one transaction per document, parents first, link row locked and guard checked, link owner as creator, a collection check inside the transaction, a `Revision` for the Git change, `GitFile` saved, `AuthenticationType.GIT` context, and `DocumentUpdateTextTask` scheduled after commit. Authorize with the owner's collection abilities, not document abilities, which `gitReadOnly` will later refuse (depends on T033, T035)
- [X] T037 [US1] Implement `server/git/GitSyncEngine.ts` with the guard, read, plan, inbound and finish steps of the plan's "Sync run": skip the listing when the folder tree id is unchanged, fail without archiving on an incomplete listing, create a `GitSyncRun` only when there is work, update progress, schedule `gitSync.progress`, emit `gitSync.run`, and store the commit and tree only after a complete pass (depends on T036)
- [X] T038 [US1] Create `server/queues/tasks/GitSyncTask.ts` per R14, with ids and trigger only in its props: hold `MutexLock.tryUsing("gitSync:<id>")`, run again if `requestedAt` moved, continue after the per-job limit, and on a temporary failure set `nextAttemptAt` with the backoff in R22 or the provider's `retryAt`. Add a static `request(link, trigger, delay?)` that sets `requestedAt` and schedules with `scheduleOptional` from `afterCommit` (depends on T037)
- [X] T039 [US1] Implement `server/git/GitConnectionTester.ts`, with tests beside it: return a `ConnectionResult` for a URL, token, branch and folder, telling all kinds in `contracts/api.md` apart, without a saved link
- [X] T040 [US1] Create `server/commands/gitLinkCreator.ts`, `server/commands/gitLinkUpdater.ts` and `server/commands/gitLinkDeleter.ts` with tests beside each: test before saving, store credentials separately, turn a unique-index violation into a validation error, increment `generation` on any configuration change, clear `blobSha` on every file row after a location change, and delete link, credentials, files and runs and clear `gitReadOnly` in one transaction (depends on T038, T039)
- [X] T041 [P] [US1] Create `server/presenters/gitLink.ts` (separate reader and manager allow lists) and `server/presenters/gitSyncRun.ts` (`error` for managers only) per the audience table in `contracts/api.md`, and export them from `server/presenters/index.ts`
- [X] T042 [US1] Create `server/routes/api/gitSync/schema.ts`, `gitSync.ts` and `index.ts` with `create`, `update`, `test`, `info`, `runs`, `sync` and `delete` per `contracts/api.md`, and mount them in `server/routes/api/index.ts`. The schema removes credentials from `repositoryUrl` before any handler runs and accepts only `from_git` for now. Check the create and update document abilities, and use `rateLimiter` and `AuthenticationType.APP` where marked. Add `runs` as a read method in `shared/helpers/AuthenticationHelper.ts` (depends on T040, T041)
- [X] T043 [US1] Send `gitSync.update` with only the link and collection id to the collection's room in `server/queues/processors/WebsocketsProcessor.ts` for every `gitSync.*` event, with a case in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T044 [P] [US1] Create `app/models/GitLink.ts`, `app/models/GitSyncRun.ts` and `app/stores/GitLinksStore.ts`, using `KeyedCoalescedFetch` keyed by collection, register the store in `app/stores/RootStore.ts`, and refetch on `gitSync.update` in `app/components/WebsocketProvider.tsx`
- [X] T045 [US1] Create `app/components/GitSync/GitLinkForm.tsx`: provider, URL, token, branch, folder (default `docs`), Test connection with a distinct explanation per kind, and before saving the FR-008 statements on shared token use and on contributors being able to change the collection. Never show a stored token; ask for it again when the URL or provider changes (depends on T044)
- [X] T046 [US1] Create `app/components/GitSync/GitSyncPanel.tsx` with state, live progress in a polite live region, skipped files, *Sync now*, edit and *Unlink* with confirmation (depends on T044)
- [X] T047 [US1] Create `app/components/Collection/CollectionSettings.tsx` with General (`CollectionEdit`) and Git tabs, the Git tab visible with `manageGitSync`, and open it from the edit action in `app/actions/definitions/collections.tsx` (depends on T045, T046)

**Checkpoint**: A collection can be linked, imported, re-synced by hand and unlinked. All US1 tests pass.

---

## Phase 4: User Story 2 - Pushes to Git update Outline (Priority: P1)

**Goal**: A push changes, moves and archives the matching documents within seconds, live, with correct credit marked *via Git*.

**Independent Test**: With a linked collection, push commits that add, edit, rename and remove files, and check documents, history and identity (quickstart scenarios 3 to 6 and 14).

### Tests for User Story 2

- [X] T048 [P] [US2] Write `server/routes/api/gitSync/webhook.test.ts`: each accepted proof on every provider, a missing, wrong or wrong-format proof, a form-encoded body, an empty generic body, identical 401 responses for bad, unknown and missing ids, 413 and 429, no work queued on rejection, 200 without work when paused or turned off, and `webhook_secret` permissions and rotation
- [X] T049 [P] [US2] Extend `server/git/GitSyncPlanner.test.ts` with every row of the reconciliation table in `data-model.md` where Git changed, was removed or moved and the document is unchanged or archived, plus rename detection by provider, by blob id and by `resource`
- [X] T050 [P] [US2] Write `server/git/GitAttribution.test.ts`: case-insensitive exact match, `_` in an email, two matches, suspended and invited users, several authors, no match, and the lookup limit
- [X] T051 [P] [US2] Add `mergeMarkdown` cases to `server/models/helpers/DocumentHelper.test.ts`: comment marks and rich attributes kept on unchanged blocks, trailing paragraph kept, and state updated
- [X] T052 [P] [US2] Extend `server/queues/tasks/GitSyncTask.test.ts`: edit, rename, move and remove; force push; missed and repeated notifications; commits on other branches and forks; an image changed alone; no revision for unchanged content; a pending edit saved in its own revision with its collaborators; children kept when a parent is removed; and nothing outside the linked collection changed (SC-007)

### Implementation for User Story 2

- [X] T053 [P] [US2] Add public `mergeMarkdown` to `server/models/helpers/DocumentHelper.tsx`, built on `mergeNodes`, `withTrailingNode` and `applyToState` (R11)
- [X] T054 [P] [US2] Implement `server/git/GitAttribution.ts` per R12 and R13: commits per path in the synced range, newest credited, others listed, member match with `lower(email) = lower(:email)` on exactly one active member, and the lookup limit with fallback to the link owner
- [X] T055 [US2] Extend `server/git/GitSyncPlanner.ts` with the rows from T049, the full matching order, moving children before a parent is archived, and changed images as a content change. A changed document on a *From Git only* link takes the Git version
- [X] T056 [US2] Extend `server/git/GitInboundApplier.ts` with update, move, archive and restore: lock the document with its state under `LOCK.NO_KEY_UPDATE` through the save, first save a revision of edits not yet in one, crediting pending collaborators from `Document.getCollaboratorKey` without consuming them, then apply `mergeMarkdown`, reuse `documentMover` and the model's archive and restore methods, and touch nothing when the rendered result is equal (depends on T053, T055)
- [X] T057 [US2] Record credit when applying changes: acting user from `GitAttribution`, `sourceMetadata.git` on document and revision per `data-model.md` → `SourceMetadata.git`, and `eventData.git` per `data-model.md` → `Event.data.git`. Let `Revision.createFromDocument` in `server/models/Revision.ts` accept the metadata, and wire it into `server/git/GitInboundApplier.ts`. Creator and authorization stay with the link owner (depends on T054, T056)
- [X] T058 [P] [US2] Expose `sourceMetadata.git` in `server/presenters/revision.ts` and `server/presenters/document.ts`, on documents only while `revision` equals `revisionCount`, and not to share visitors; remove `git.authorEmail` and `git.ownerId` for non-admins in `server/presenters/event.ts`. Test each in a file beside its presenter
- [X] T059 [P] [US2] Set `via: "git"` in `server/queues/tasks/DocumentPublishedNotificationsTask.ts` and `server/queues/tasks/RevisionCreatedNotificationsTask.ts` for Git changes, and show it in `app/models/Notification.ts` and `server/emails/templates/DocumentPublishedOrUpdatedEmail.tsx`
- [X] T060 [P] [US2] Change the webhook path pattern in `server/routes/api/index.ts` to `/\.webhooks?$/` and give its parser a 5 MB `formLimit` and `textLimit`; check in `server/routes/api/index.test.ts` that existing `*.webhooks` routes still keep the raw body
- [X] T061 [US2] Add `gitSync.webhook` and `gitSync.webhook_secret` to `server/routes/api/gitSync/gitSync.ts` and `schema.ts` per `contracts/webhook.md`, with proof checks in `server/git/webhookProof.ts`: any one valid proof, `safeEqual`, a random secret for unknown links, one response for every rejection, and the per-address limit (depends on T060)
- [X] T062 [US2] Show the webhook URL, reveal, copy and rotate for the secret, provider steps and the ready-to-copy `curl` example in `app/components/GitSync/GitSyncPanel.tsx` (depends on T061)
- [X] T063 [US2] Show "via Git", the commit link, an unmatched author's name and the other authors in `app/scenes/Document/components/History/utils.ts`, `RevisionListItem.tsx` and `EventListItem.tsx` beside it, and `app/components/DocumentMeta.tsx`; add the fields to `app/models/Revision.ts` and `app/models/Document.ts` (depends on T058)

**Checkpoint**: Inbound sync is complete. US1 and US2 can be released as *From Git only*.

---

## Phase 5: User Story 3 - Edits in Outline reach Git (Priority: P2)

**Goal**: Publishing, editing, moving or removing a document in Outline becomes a commit authored by the editor and committed by "Outline". Documents on *From Git only* links are read-only.

**Independent Test**: With a two-way link made by the factory, publish, edit, move and archive documents, then inspect the commits; with a *From Git only* link, try to edit by every route (quickstart scenarios 7, 9 and 12).

**⚠️** Do not make *Two-way* selectable in this phase. T092 does that once US5 is complete.

### Tests for User Story 3

- [X] T064 [P] [US3] Write `server/git/push/GitPusher.test.ts` against real Git: `git index-pack --strict` on generated packs, `git receive-pack --stateless-rpc` on a temporary bare repository, nested trees, deletions, file modes kept, `branch_moved`, `write_refused`, SHA-256 repositories refused, and paths outside the folder refused
- [X] T065 [P] [US3] Extend `server/git/GitFileCodec.test.ts` for writing: unknown fields and comments kept byte for byte, an existing `type` kept, long titles kept, `generated` and `description` alone not a change, relative links and images, and read/write/read equality
- [X] T066 [P] [US3] Extend `server/git/GitPathMapper.test.ts` for writing: collisions ignoring case and Unicode form, reserved names, names kept after a title change, children of `foo.md` and `foo/index.md`, and moves
- [X] T067 [P] [US3] Write `server/git/GitOutboundWriter.test.ts`: grouping, author, committer and co-authors, header injection in names, batches, attachments outside the collection not sent, drafts and templates not sent, and Outline-written images removed when unused
- [X] T068 [P] [US3] Extend `server/queues/tasks/GitSyncTask.test.ts` for outbound: one commit for several edits, `resource` in new files, move, archive, delete, unpublish and move out, existing documents after the first import, a refused write kept and retried, a crash after the push, a moved branch, and no loop from Outline's own commit
- [X] T069 [P] [US3] Test every document ability with `gitReadOnly` on and off in `server/policies/document.test.ts`

### Implementation for User Story 3

- [X] T070 [P] [US3] Implement blob, tree and commit encoding in `server/git/push/objects.ts`, pack encoding in `server/git/push/pack.ts` and packet lines in `server/git/push/pktLine.ts`, using only `node:crypto` and `node:zlib` (R4)
- [X] T071 [US3] Implement `server/git/push/GitPusher.ts` with `push` and `canWrite` per `contracts/git-provider.md`: requests go through `server/git/providers/request.ts`, the only reference is `refs/heads/<branch>` with the expected old id, every path is checked to be inside the folder, and rejections map to `branch_moved` or `write_refused` (depends on T070)
- [X] T072 [P] [US3] Implement writing in `server/git/GitFileCodec.ts` per R9 and `contracts/git-files.md`, replacing only the front matter segments Outline owns and checking the result by parsing it. Reuse `server/models/helpers/OKFHelper.ts` by exposing its owned fields
- [X] T073 [P] [US3] Implement outbound names and folders in `server/git/GitPathMapper.ts` using `serializeFilename`, per the "Writing" section of `contracts/git-files.md` and R8 for generated parents
- [X] T074 [P] [US3] Create `server/queues/processors/GitSyncDocumentsProcessor.ts`, with tests beside it: for the document events in the plan's trigger table, including moves into and out of a linked collection, ignore `authType: git`, set `changedAt` only if empty per `data-model.md` → `GitFile.changedAt`, and request a run 60 seconds after it. Do nothing for *From Git only* links
- [X] T075 [US3] Implement `server/git/GitOutboundWriter.ts`: render due documents, collect accepted images owned by published documents in the collection, find the editors since the last sync from `lastModifiedById`, `Revision.collaboratorIds` and the pending collaborator key, build messages, group commits per `contracts/git-files.md`, push, and save the new baseline (depends on T071, T072, T073)
- [X] T076 [US3] Extend `server/git/GitSyncPlanner.ts` with the reconciliation rows where only the document changed, moved, left or is new, equal rendered results, and "moved / moved"; skip rows that write to Git for `from_git` links
- [X] T077 [US3] Add the outbound step to `server/git/GitSyncEngine.ts`: guard before the push, start again from the new head up to 3 times when the branch moved, recognize own commits by content (R17), commit existing documents after the first import, and reschedule for documents not yet due. When a document and its file both changed, leave both untouched and report it until US5 (depends on T075, T076)
- [X] T078 [US3] Use `GitPusher.canWrite` for two-way links in `server/git/GitConnectionTester.ts` and return `canWrite` and `write_refused` (depends on T071)
- [X] T079 [P] [US3] Apply `gitReadOnly` to `update`, `move`, `archive`, `delete`, `unpublish` and `unarchive` in `server/policies/document.ts`, and move `createChildDocument`, `pin`, `updateInsights` and `manageUsers` to a shared helper without the flag (R18), so commenting, sharing and managing access are unaffected
- [X] T080 [US3] Set and clear `gitReadOnly` in `server/git/GitInboundApplier.ts`, `server/commands/gitLinkCreator.ts`, `server/commands/gitLinkUpdater.ts` and `server/commands/gitLinkDeleter.ts` as the direction or association changes, and call `AuthenticationExtension.invalidate({ collectionId })` after commit. Check that duplicates of a read-only document are editable (depends on T079)
- [X] T081 [US3] Test that REST update, move and revision restore in `server/routes/api/documents/documents.test.ts`, the MCP document tools in `server/mcp/tools/`, and the collaboration server in `server/collaboration/AuthenticationExtension.test.ts` refuse to change a read-only document while comments still work (depends on T080)
- [X] T082 [US3] Return `file` (`path`, `openUrl`, `readOnly`, `conflict`) from `gitSync.info` for a `documentId` in `server/routes/api/gitSync/gitSync.ts`, checking read access to the document, and add it to `app/stores/GitLinksStore.ts`
- [X] T083 [US3] Show a read-only notice with a link to the file in Git in `app/scenes/Document/components/Notices.tsx`, for people who could otherwise edit (depends on T082)

**Checkpoint**: Outbound sync works on links made by the factory. *Two-way* is still not selectable.

---

## Phase 6: User Story 5 - Keep both versions when both sides change (Priority: P2)

**Goal**: When a file and its document both change, both versions survive and the document shows a notice.

**Independent Test**: Change the same file and document between syncs and check both versions (quickstart scenario 8).

### Tests for User Story 5

- [X] T084 [P] [US5] Extend `server/git/GitSyncPlanner.test.ts` with the "changed / changed", "removed / changed", "changed / archived" and "changed / deleted" rows of `data-model.md`, and numbered copies when one is unresolved
- [X] T085 [P] [US5] Extend `server/queues/tasks/GitSyncTask.test.ts`: a conflict found from either direction, a refused copy leaving the document unchanged, a later conflict not overwriting the first copy, the copy never imported, the notice cleared when the copy is deleted, and a crash between copy and update
- [X] T086 [P] [US5] Extend `server/routes/api/gitSync/gitSync.test.ts` for `dismiss_conflict`: editors allowed, readers refused, and a dismissed notice returning after a new conflict

### Implementation for User Story 5

- [X] T087 [US5] Add the conflict rows and copy naming (R16) to `server/git/GitSyncPlanner.ts`, replacing the placeholder from T077
- [X] T088 [US5] Commit conflict copies without `resource` in `server/git/GitOutboundWriter.ts`, never changing or removing an existing copy (depends on T087)
- [X] T089 [US5] Add the conflict step to `server/git/GitSyncEngine.ts` before inbound changes: only after the copy is committed does the document take the Git version, with the Outline version saved as a revision. Set and clear the state per `data-model.md` → `GitFile.conflictPath`, `GitFile.conflictAt` and `GitFile.conflictDismissedAt` (depends on T088)
- [X] T090 [US5] Add `gitSync.dismiss_conflict` to `server/routes/api/gitSync/gitSync.ts` and `schema.ts`, with an action in `app/stores/GitLinksStore.ts`
- [X] T091 [US5] Show the conflict notice with a link to the copy and *Dismiss* for editors in `app/scenes/Document/components/Notices.tsx` (depends on T090)
- [X] T092 [US5] Make *Two-way* selectable: accept `two_way` in `server/routes/api/gitSync/schema.ts` with the *export* check in `gitSync.ts` beside it, make it the default per `data-model.md` → `GitLink.direction`, and add the direction choice and the FR-008 statement about published documents, names and emails to `app/components/GitSync/GitLinkForm.tsx`. Update the `two_way` cases in `server/routes/api/gitSync/gitSync.test.ts` (depends on all other US3 and US5 tasks)

**Checkpoint**: Two-way sync is complete. US3 and US5 can be released together.

---

## Phase 7: User Story 4 - See sync status and diagnose problems (Priority: P2)

**Goal**: Readers see where content lives, managers can diagnose failures, and share visitors see only the badge.

**Independent Test**: Compare what a manager, a reader and an anonymous share visitor receive for healthy and failing links (quickstart scenarios 2 and 10).

### Tests for User Story 4

- [X] T093 [P] [US4] Write `server/presenters/gitLink.test.ts` and `server/presenters/gitSyncRun.test.ts`, asserting the exact set of keys for each audience against the table in `contracts/api.md`
- [X] T094 [P] [US4] Extend `server/routes/api/shares/shares.test.ts`: badge fields only on a collection share, and nothing when hidden, turned off, or for a document share

### Implementation for User Story 4

- [X] T095 [US4] Add the share visitor presenter to `server/presenters/gitLink.ts` and return it as `data.gitSync` from `shares.info` in `server/routes/api/shares/shares.ts`
- [X] T096 [US4] Create `app/components/GitSync/GitSyncBadge.tsx`: a labelled button showing repository, branch, last commit and time, *Open in Git*, and a link to the panel for signed-in readers. Pass URLs through `sanitizeUrl`, and never show state by color alone
- [X] T097 [US4] Show the badge in `app/scenes/Collection/components/CollectionMeta.tsx` (the line below the title; `Header.tsx` is the heading itself) and `app/scenes/Shared/Collection.tsx`, visible with `readGitSync` or share data (depends on T096, T095)
- [X] T098 [US4] Extend `app/components/GitSync/GitSyncPanel.tsx` with owner, recent runs, kind and time of the last error with a plain explanation of each kind, and for managers the operation, repository path, status, file and provider message (depends on T097)
- [X] T099 [US4] Let readers without `manageGitSync` open the panel, without its controls or the secret, from the badge and an action in `app/actions/definitions/collections.tsx` (depends on T098)
- [X] T100 [US4] Add the `showOnShare` switch to `app/components/GitSync/GitLinkForm.tsx`, stating that the repository address will be public on shared pages, per `data-model.md` → `GitLink.showOnShare`

**Checkpoint**: Managers can diagnose a wrong token, wrong URL or proxy page without server logs (SC-011).

---

## Phase 8: User Story 6 - Links survive people leaving (Priority: P3)

**Goal**: A link pauses when its owner leaves, managers are told, and one of them can take over and catch up.

**Independent Test**: Suspend the owner, push and edit, confirm that nothing syncs, take over as another manager, and confirm that both sides converge (quickstart scenarios 11 and 15).

### Tests for User Story 6

- [X] T101 [P] [US6] Write `server/queues/processors/GitSyncAccessProcessor.test.ts` for each event the plan lists under "Permission changes", including access kept through another group, an archived collection, and restoring one whose owner is ineligible
- [X] T102 [P] [US6] Write `server/commands/gitLinkTakeover.test.ts`: a wrong token changes nothing, the old token is erased, `generation` and owner change, catch-up is requested, and *export* is required for two-way links
- [X] T103 [P] [US6] Write `server/queues/tasks/GitSyncNotificationsTask.test.ts` and test both templates' send paths directly in `server/emails/templates/NotificationEmails.test.ts`: recipients, the workspace admin fallback, one failure notice until a success, and no mail to unsubscribed or missing recipients
- [X] T104 [P] [US6] Write `server/queues/tasks/GitSyncScheduleTask.test.ts`: active and failing links scheduled, paused and disabled ones not, `nextAttemptAt` respected, ineligible owners paused, and old runs removed while the newest 20 are kept

### Implementation for User Story 6

- [X] T105 [P] [US6] Create `server/queues/processors/GitSyncAccessProcessor.ts` for the plan's event list: re-evaluate the owner through `GitLinkGuard`, pause or resume, and emit `gitSync.paused`
- [X] T106 [P] [US6] Create `server/commands/gitLinkTakeover.ts`: test the new token, replace the old one, set the caller as owner, increment `generation`, emit `gitSync.owner_changed` and request a run with trigger `takeover`
- [X] T107 [US6] Add `gitSync.takeover` to `server/routes/api/gitSync/gitSync.ts` and `schema.ts` per `contracts/api.md`, with permission and API-key cases in `server/routes/api/gitSync/gitSync.test.ts` (depends on T106)
- [X] T108 [P] [US6] Create `server/emails/templates/GitSyncPausedEmail.tsx` and `server/emails/templates/GitSyncFailingEmail.tsx`, reloading the recipient and checking the subscription in `beforeSend`
- [X] T109 [US6] Create `server/queues/tasks/GitSyncNotificationsTask.ts` with the recipients in the plan's "Notifications" note, scheduled on `gitSync.paused` from `server/queues/processors/NotificationsProcessor.ts` and from `server/queues/tasks/GitSyncTask.ts` after 5 failures in a row, using `data-model.md` → `GitLink.failureCount` and `GitLink.failureNotifiedAt` (depends on T108)
- [X] T110 [P] [US6] Create `server/queues/tasks/GitSyncScheduleTask.ts` as an hourly `CronTask` spread over 10 minutes: schedule due links, re-check owners, and remove old runs per the retention rule in `data-model.md` → `GitSyncRun`
- [X] T111 [US6] Show both notification types in `app/models/Notification.ts` and `app/scenes/Settings/Notifications.tsx`, linking to the collection's sync panel (depends on T109)
- [X] T112 [US6] Create `app/components/GitSync/TakeoverDialog.tsx` and show the pause reason and **Take over** in `app/components/GitSync/GitSyncPanel.tsx` (depends on T107)
- [X] T113 [US6] Extend `server/queues/tasks/GitSyncTask.test.ts`: suspend the owner between two requests and check that no further request is made; after takeover, both sides converge; unlinking during a run stops it (depends on T106, T105)

**Checkpoint**: Nothing uses a token after its owner is suspended (SC-009), and paused links catch up after takeover.

---

## Phase 9: User Story 7 - Control the feature for the workspace (Priority: P3)

**Goal**: Workspace admins can turn Git sync off and on under Settings → Features.

**Independent Test**: Toggle the setting with active links and observe both directions (quickstart scenario 13).

### Tests for User Story 7

- [X] T114 [P] [US7] Extend `server/routes/api/teams/teams.test.ts` and `server/queues/tasks/GitSyncTask.test.ts`: only admins can change the preference, queued and new work stops in both directions, every `gitSync.*` management endpoint is refused, badges disappear, links are kept, and turning it on catches up only links whose owners are eligible

### Implementation for User Story 7

- [X] T115 [US7] Accept `TeamPreference.GitSync` in `server/routes/api/teams/schema.ts`, and in `server/commands/teamUpdater.ts` request a run for every active link after commit when it is turned on
- [X] T116 [US7] Create `app/scenes/Settings/Features.tsx` with the Git sync switch, visible with the team's `manageGitSync`; add it to `app/hooks/useSettingsConfig.ts` and remove the `/settings/features` redirect in `app/routes/settings.tsx` (depends on T115)
- [X] T117 [US7] Refetch policies when the preference changes so open badges and Git tabs disappear without a reload, in `app/components/WebsocketProvider.tsx` and `app/stores/GitLinksStore.ts` (depends on T115)

**Checkpoint**: All user stories are complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, security checks and end-to-end validation

- [X] T118 [P] Add `timing()` to `server/logging/Metrics.ts` and record the metrics in the plan's "Metrics" note from `server/git/GitSyncEngine.ts` and `server/queues/tasks/GitSyncScheduleTask.ts`. Log errors with link id, provider, operation, kind and status only
- [X] T119 [P] Write `server/git/credentialLeak.test.ts`: run create, test, sync, failure and takeover with a known token, then search captured logs at `silly` level, stored events, runs, task props and every API response for it. The webhook secret may appear only in `gitSync.webhook_secret` (SC-008)
- [X] T120 [P] Write `server/git/convergence.test.ts`: seeded random edits, moves and removals on both sides, with missed notifications, force pushes and pauses, always ending with equal content and no lost version (SC-004, SC-006)
- [X] T121 [P] Write `server/git/roundTrip.test.ts`: link an unpacked OKF export of a varied collection and check that it creates no duplicates and no unneeded commits
- [X] T122 Measure a 50-file push and a 10,000-file import against the plan's performance goals with the helper in `server/test/gitRepository.ts`, and fix slow queries or serial requests found in `server/git/GitSyncEngine.ts`
- [X] T123 [P] Check keyboard use, focus, labels, live regions and mobile layout of the components in `app/components/GitSync/` and `app/scenes/Settings/Features.tsx`, and fix what fails
- [X] T124 Run `yarn tsc`, `yarn lint`, `yarn format` and the automated checks in `specs/001-git-backed-collections/quickstart.md`, and fix all failures
- [X] T125 Run the 15 manual scenarios and the credential check in `specs/001-git-backed-collections/quickstart.md` against a real Gitea server, and fix any difference from the expected results (depends on T124)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──▶ Foundational ──▶ US1 ──▶ US2 ──▶ US3 ──▶ US5
                            │       └────▶ US6 (two-way cases need US5)
                            ├────▶ US4 (file errors for writes need US3)
                            └────▶ US7 (catch-up of edits needs US3)
All stories ──▶ Polish
```

- **US1 (P1)**: needs only the foundation.
- **US2 (P1)**: extends the planner, applier and engine from US1.
- **US3 (P2)**: needs US2, because recognizing Outline's own commits relies on inbound comparison.
- **US5 (P2)**: needs US3. T092 is the last task of the pair and the only one that makes *Two-way* available.
- **US4 (P2)**: needs US1. It can be built alongside US3 and US5.
- **US6 (P3)**: needs US1 for its commands and US2 for catch-up.
- **US7 (P3)**: needs US1. The guard already obeys the setting.

The stories build on one sync engine, so they are independently testable but not all independently buildable.

### Within each story

- Tests first, failing, then implementation.
- Codecs and planner, then applier or writer, then engine, then routes, then interface.
- Tasks that name the same file run in the order listed. This matters most for `GitSyncPlanner.ts`, `GitSyncEngine.ts`, `gitSync.ts`, `GitSyncPanel.tsx` and `GitSyncTask.test.ts`. When US4 or US7 is built alongside US3, agree on who edits these first.

### Parallel opportunities

- All of Phase 1.
- The five models (T007–T011) after the migration, and the three providers (T022–T024) after the interface.
- The test tasks at the start of each story.
- After US1, one person can take US4 while another continues with US2, US3 and US5.

---

## Parallel Examples

```text
Foundation    T007 GitLink · T008 GitLinkCredential · T009 GitFile · T010 GitAsset · T011 GitSyncRun
              T022 GitHub · T023 GitLab · T024 Gitea
US1           T025 · T026 · T027 · T028 · T029, then T031 · T034 · T041 · T044
US2           T048 · T049 · T050 · T051 · T052, then T053 · T054 · T058 · T059 · T060
US3           T064 · T065 · T066 · T067 · T068 · T069, then T070 · T072 · T073 · T074 · T079
US5           T084 · T085 · T086
US4           T093 · T094
US6           T101 · T102 · T103 · T104, then T105 · T106 · T108 · T110
US7           T114 alongside any US6 interface task
Polish        T118 · T119 · T120 · T121 · T123
```

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 and 2.
2. Complete Phase 3 (US1) and validate it with quickstart scenarios 1 and 2. This alone replaces copying and pasting.
3. Add Phase 4 (US2) before giving it to design partners, since stale content is their main complaint.

### Incremental delivery

| Release | Phases | What users get |
|---|---|---|
| 1 | 1–4 | *From Git only* links with live updates, behind the `gitSync` flag |
| 2 | 5 and 6, together | Two-way sync, conflicts and read-only documents |
| 3 | 7 | Badge, share badge and full diagnosis |
| 4 | 8 and 9 | Takeover, notifications, hourly catch-up and the workspace switch |
| 5 | 10 | Beta exit checks |

In release 1, documents from Git are not yet read-only. An edit made in Outline is kept as a revision and replaced by the next change from Git to that file.

### Notes

- Commit after each task or small group, and stop at any checkpoint to validate a story alone.
- Nine spec decisions differ from the PRD and still await confirmation (see `spec.md`, "Decisions that differ from the PRD"). They are isolated in the guard, webhook proof, `resource` resolver, presenters and attribution.
