---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/webhook.md, contracts/repository-format.md, quickstart.md

**Tests**: Included. quickstart.md lists test files and a table of "tests that must exist" for the safety outcomes (SC-007 to SC-010, FR-009, FR-012, FR-020, FR-033, FR-034, FR-045), and plan.md names collocated `*.test.ts` files. Test tasks come first in each story and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story. Each story ends in a checkpoint at which it can be tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on unfinished tasks)
- **[Story]**: Which user story the task belongs to (US1 to US6)
- Every task names the files it touches

## Path Conventions

Monorepo, as in plan.md "Project Structure":

- Plugin server code: `plugins/gitsync/server/`
- Core server code: `server/models/`, `server/migrations/`, `server/policies/`, `server/presenters/`
- Shared types and limits: `shared/`
- Client code: `app/`
- Tests are collocated `*.test.ts` files. No new test directory is created. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

Rules that apply to every task (from `AGENTS.md`): no `any`, no new Markdown files outside `specs/`, named exports, JSDoc on every exported member, `yarn` for dependencies, migrations created with `yarn sequelize migration:create --name=...`.

Field constraints are not repeated in tasks. Where a task implements a field, it cites the field in [data-model.md](./data-model.md) as `Entity.field`; that document is the source for types, lengths, enum values, nullability and validation.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The plugin skeleton, the new dependency, and shared types that everything else imports

- [X] T001 Create the plugin skeleton: `plugins/gitsync/plugin.json` (id `gitsync`, name, description, priority, following `plugins/webhooks/plugin.json`) and `plugins/gitsync/server/index.ts` with an empty `PluginManager` registration to which later tasks add routes, processors, tasks and email templates
- [X] T002 Add `isomorphic-git` with `yarn add --exact isomorphic-git` (latest 1.x; updates `package.json` and `yarn.lock`), and confirm the `http` plugin contract of the installed version (streamed request and response bodies) against its documentation, as research.md R1 asks
- [X] T003 [P] Add `GIT_SYNC_ENABLED` (boolean, default `false`) in `plugins/gitsync/server/env.ts` following another plugin's `env.ts`, and document it in `.env.sample` (research.md R11)
- [X] T004 [P] Create `shared/types/gitSync.ts` and export it from `shared/types/index.ts`: enums for data-model.md `GitLink.provider`, `GitLink.direction`, `GitLink.state`, `GitLink.pausedReason`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, the warning codes of `GitSyncRun.warnings`, and `SyncError.code`; interfaces for the `SyncError` value object (`SyncError.code`, `SyncError.summary`, `SyncError.detail`, `SyncError.occurredAt`), a run warning, and the `GitSyncedDocument.images` entry
- [X] T005 [P] Add `GitSyncValidation` to `shared/validations.ts` with the limits in research.md R15 and the maximum lengths of data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder` and `GitSyncedDocument.path`
- [X] T006 [P] Add `TeamPreference.GitSync` in `shared/types/team.ts` with default `true` in `TeamPreferenceDefaults` in `shared/constants.ts`, and accept it in the `teams.update` schema in `server/routes/api/teams/schema.ts` (data-model.md "Changes to existing models", `Team.preferences`; FR-001)
- [X] T007 [P] Add the event names listed for `Event` in data-model.md "Changes to existing models" (`gitLinks.create`, `gitLinks.update`, `gitLinks.takeover`, `gitLinks.pause`, `gitLinks.resume`, `gitLinks.delete`, `gitSyncRuns.finish`) and their event types to `server/types.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, the Git transport and the two safety components (`LinkedCollectionScope`, `LinkAuthority`) that plan.md says no version of the feature may run without

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database and models

- [X] T008 Create the `git_links` migration in `server/migrations/` with every column, foreign key rule and index of data-model.md `GitLink` (`GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.createdById`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.state`, `GitLink.pausedReason`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.consecutiveFailures`), including the unique index on `collectionId` (FR-003)
- [X] T009 Create the `git_link_credentials` migration in `server/migrations/` per data-model.md `GitLinkCredential` (`GitLinkCredential.gitLinkId` unique with cascade, `GitLinkCredential.teamId`, `GitLinkCredential.username`, `GitLinkCredential.accessToken`, `GitLinkCredential.webhookSecret`, `GitLinkCredential.repositoryUrl`)
- [X] T010 Create the `git_sync_runs` migration in `server/migrations/` per data-model.md `GitSyncRun` (`GitSyncRun.gitLinkId`, `GitSyncRun.teamId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.ref`, `GitSyncRun.commit`, `GitSyncRun.documentId`, `GitSyncRun.filesTotal`, `GitSyncRun.filesProcessed`, `GitSyncRun.filesChanged`, `GitSyncRun.warnings`, `GitSyncRun.warningCount`, `GitSyncRun.error`, `GitSyncRun.attempts`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`, `GitSyncRun.createdAt`), with the `(gitLinkId, createdAt)` index and the partial index on pending runs
- [X] T011 Create the `git_synced_documents` migration in `server/migrations/` per data-model.md `GitSyncedDocument` (`GitSyncedDocument.gitLinkId`, `GitSyncedDocument.teamId`, `GitSyncedDocument.documentId`, `GitSyncedDocument.path`, `GitSyncedDocument.blobSha`, `GitSyncedDocument.contentHash`, `GitSyncedDocument.lastSyncedCommit`, `GitSyncedDocument.images`, `GitSyncedDocument.conflictPath`, `GitSyncedDocument.conflictedAt`), with unique `(documentId)` and unique `(gitLinkId, path)`
- [X] T012 Create the migration in `server/migrations/` that adds the nullable column of data-model.md `Collection.gitSyncDirection` to `collections`, then run `yarn db:migrate` to confirm T008 to T012 apply and roll back cleanly
- [X] T013 [P] Write `server/models/GitLink.test.ts` (must fail first): the "Validation" rules of data-model.md `GitLink` for `GitLink.repositoryUrl`, `GitLink.branch` and `GitLink.folder` (each accepted and rejected form listed there, including user info in the URL, `..` segments, backslashes, encoded separators, leading `-`, trailing `.lock`), personal collections rejected, a collection of another team rejected, a second link for the same `GitLink.collectionId` rejected, and credentials not loaded by default
- [X] T014 [P] Create `server/models/GitLink.ts`: non-paranoid model for data-model.md `GitLink` with all fields cited in T008, the model-level validation listed under "Validation" there, associations to `Team`, `Collection`, owner and creator `User`, a `hasOne` credential that is not in the default scope, and folder normalization per `GitLink.folder`
- [X] T015 [P] Create `server/models/GitLinkCredential.ts` per data-model.md `GitLinkCredential`, following `server/models/IntegrationAuthentication.ts`: `@Encrypted` and `@SkipChangeset` on `GitLinkCredential.username`, `GitLinkCredential.accessToken` and `GitLinkCredential.webhookSecret`; plain `GitLinkCredential.repositoryUrl`; a static helper that generates a webhook secret in the form `GitLinkCredential.webhookSecret` defines
- [X] T016 [P] Create `server/models/GitSyncRun.ts` per data-model.md `GitSyncRun` with the fields cited in T010, typed `GitSyncRun.warnings` and `GitSyncRun.error`, a method that appends a warning respecting the cap defined for `GitSyncRun.warnings` while always incrementing `GitSyncRun.warningCount`, a method that enforces the "Status transitions" listed there, and a static method that applies the "Retention" rule; JSON attributes are replaced, never mutated in place
- [X] T017 [P] Create `server/models/GitSyncedDocument.ts` per data-model.md `GitSyncedDocument` with the fields cited in T011 and typed `GitSyncedDocument.images`
- [X] T018 Add `gitSyncDirection` to `server/models/Collection.ts` per data-model.md `Collection.gitSyncDirection`, and export the four new models from `server/models/index.ts` (depends on T014 to T017)
- [X] T019 [P] Add `buildGitLink`, `buildGitLinkCredential`, `buildGitSyncRun` and `buildGitSyncedDocument` to `server/test/factories.ts`
- [X] T020 [P] Create `server/policies/gitLink.ts` and register it in `server/policies/index.ts`: reading link status follows `read` on the collection and every other ability follows `update` on the collection (contracts/api.md "Manage" and "Read"; FR-002)

### Git transport

- [X] T021 [P] Write `plugins/gitsync/server/git/GitUrl.test.ts` (must fail first): HTTPS only, embedded user and token split off and never present in the normalized result, query and fragment rejected, `.git` suffix handling, same-repository comparison by origin and path (FR-012), and the *Open in Git* address for each value of data-model.md `GitLink.provider` with branch and folder
- [X] T022 [P] Create `plugins/gitsync/server/git/GitUrl.ts`: parse and normalize a repository URL, split embedded credentials, compare two URLs for same origin and repository path, and build `openInGitUrl` (FR-006, contracts/api.md `GitLinkPublic`)
- [X] T023 [P] Write `plugins/gitsync/server/sync/SyncErrorSanitizer.test.ts` (must fail first): user info and query removed from the address; excerpt converted to plain text and cut to the length defined for data-model.md `SyncError.detail`; the token, its Basic-auth encoding and the webhook secret replaced wherever they occur; `address_not_permitted` has no status and no excerpt; `SyncError.summary` is built from `SyncError.code` only
- [X] T024 [P] Create `plugins/gitsync/server/sync/SyncErrorSanitizer.ts` that turns a transport failure into the data-model.md `SyncError` value object at the moment it is recorded (research.md R9; FR-008, FR-044, FR-047)
- [X] T025 Create `plugins/gitsync/server/git/GitTestServer.ts`, a test helper that builds a local bare repository in a temporary directory and serves the smart HTTP protocol to an injected HTTP client, with helpers to commit, rename, delete, force-push and to answer with redirects or fixed status codes (plan.md "Testing")
- [X] T026 Write `plugins/gitsync/server/git/GitTransport.test.ts` (must fail first; `// @vitest-isolate true`): the quickstart.md rows for FR-009 and FR-012 — a private address is refused without the allow-list, also when a public address redirects to it, and no response content is returned; a request to another origin or outside the repository path carries no `Authorization` header; a cross-origin redirect fails with `redirect_not_permitted`; credentials saved for another URL (`GitLinkCredential.repositoryUrl`) are refused; reading stops at the fetch byte limit while streaming; each failure maps to the right `SyncError.code`; the temporary directory is removed after success and after failure
- [X] T027 Create `plugins/gitsync/server/git/httpClient.ts`: the `isomorphic-git` HTTP client built on `server/utils/fetch.ts` with `redirect: "manual"`, same-origin redirects followed and filtered again, the `Authorization` header added only for the stored repository's origin and path, the Basic-auth user name per provider, and bytes counted while streaming (research.md R1, R2, R15)
- [X] T028 Create `plugins/gitsync/server/git/GitTransport.ts` with the read operations: test connection, shallow single-branch fetch into a per-run temporary directory, list the tree under a folder with entry modes, read a blob, walk the fetched log for a path, ancestry check between two commits, and cleanup; every error leaves through `SyncErrorSanitizer` (research.md R1 to R3; makes T026 pass)

### Scope, authority and file format

- [X] T029 [P] Write `plugins/gitsync/server/sync/LinkedCollectionScope.test.ts` (must fail first): a document in another collection, in another workspace, or permanently deleted is never returned; a `resource` URL of another origin resolves to nothing; archived documents of the linked collection are found for restore
- [X] T030 [P] Create `plugins/gitsync/server/sync/LinkedCollectionScope.ts`: the only document access used by sync, adding the link's `teamId` and `collectionId` to every query, resolving a `resource` value only for this workspace's origin, and using the loaded model's `id` afterwards (research.md R6; FR-022, FR-023)
- [X] T031 [P] Write `plugins/gitsync/server/sync/LinkAuthority.test.ts` (must fail first): every condition of "Derived, not stored: `isOperational`" in data-model.md `GitLink`; pausing sets `GitLink.state` and the matching `GitLink.pausedReason` and records `gitLinks.pause` once; the workspace switch being off does not change `GitLink.state`
- [X] T032 Create `plugins/gitsync/server/sync/LinkAuthority.ts`: evaluate `isOperational` (installation switch from `plugins/gitsync/server/env.ts`, `TeamPreference.GitSync`, collection active, state, owner active with `can(owner, "update", collection)`), and pause the link with a reason and a `gitLinks.pause` event when the owner no longer qualifies (research.md R6; FR-024, FR-037)
- [X] T033 [P] Extend `server/models/helpers/OKFHelper.ts`, with tests in a new collocated `server/models/helpers/OKFHelper.test.ts`: parse front matter from a Markdown file (invalid YAML reported, not thrown past the caller), parse a `resource` value into origin and document identifier, and write a file while keeping front matter keys Outline does not own (contracts/repository-format.md "Front matter"; research.md R13)

**Checkpoint**: Migrations apply, `yarn test server/models/GitLink.test.ts plugins/gitsync/server/git plugins/gitsync/server/sync` passes, and a link can be built in tests. User stories can start.

---

## Phase 3: User Story 1 - Link a collection and import from Git (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a repository folder, tests the connection, saves, and the folder's Markdown files are imported as nested documents with their images.

**Independent Test**: Link an empty collection to a repository folder containing nested Markdown files and images, and confirm that the collection shows the same tree, titles, content and images (quickstart.md scenarios 1, 2, 8 and 12).

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail.

- [X] T034 [P] [US1] Write `plugins/gitsync/server/api/gitLinks.test.ts` for `gitLinks.create`, `gitLinks.test` and `gitLinks.info` by `collectionId` (contracts/api.md): `403` for a member without Manage and for a non-member; API-key authentication rejected on create and test; slug `collectionId` succeeds and the stored `GitLink.collectionId` is the UUID; a URL with embedded credentials is stored and returned without them and the token is used; validation errors do not echo the URL or token; personal collection and already linked collection rejected; `400` when the installation or workspace switch is off and `data: null` from info; `collections.gitSyncDirection` written in the same transaction; a `link_created` run is pending after commit; test connection saves nothing and returns `address_not_permitted` without status or excerpt; rate limits applied
- [X] T035 [P] [US1] Write `server/presenters/gitLink.test.ts`: the public, reader and manager presenters return exactly the fields of `GitLinkPublic`, `GitLinkReader` and `GitLinkManager` in contracts/api.md, no presenter has a token field, `state` is `disabled` when a switch is off, and `lastErrorDetail` appears only for managers
- [X] T036 [P] [US1] Write `plugins/gitsync/server/sync/PathMapper.test.ts`, `plugins/gitsync/server/sync/OKFReader.test.ts` and `plugins/gitsync/server/sync/TreeDiffer.test.ts`: layout rules of contracts/repository-format.md (parent from `index.md`, from `{dir}.md`, or an empty parent; reserved and ignored files; symbolic links and submodules skipped with `unsupported_entry`; path order), paths that escape the folder rejected (FR-019), title fallbacks, invalid front matter as a warning, and tree-against-manifest differences by path and blob identifier
- [X] T037 [P] [US1] Write the first-import cases in `plugins/gitsync/server/tasks/GitSyncTask.test.ts` (`// @vitest-isolate true`, using `GitTestServer`): spec.md US1 scenario 3; documents created published in the linked collection with a manifest row each; a file over the size limit and a file with invalid front matter are skipped with warnings while the rest is imported; more files than the first-import limit fails the run with `limit_exceeded`; relative and absolute images become attachments and a relative image outside the repository, of a non-image type, or too large is left as written with a warning; progress counters are updated; the run ends `succeeded` or `succeeded_with_warnings` and `GitLink.lastSyncedCommit` is set; a link that is not operational produces a `skipped` run and no document

### Implementation for User Story 1

- [X] T038 [P] [US1] Create `plugins/gitsync/server/api/schema.ts` with Zod schemas for `gitLinks.create`, `gitLinks.test` and `gitLinks.info` per contracts/api.md, using `GitSyncValidation` and the enums for data-model.md `GitLink.provider` and `GitLink.direction`; a transform splits embedded credentials off `repositoryUrl` with `GitUrl` before any error message can contain the original string (research.md R9)
- [X] T039 [P] [US1] Create `server/presenters/gitLink.ts` with three exported presenters for the columns of data-model.md "Who may see what" and the shapes in contracts/api.md, reading `SyncError.summary` for readers and `SyncError.detail` for managers from `GitLink.lastError` (makes T035 pass)
- [X] T040 [US1] Create `plugins/gitsync/server/api/gitLinks.ts` with `gitLinks.create` (APP only, Manage, `TenPerHour`; one transaction creating the link with the caller as `GitLink.ownerId`, the credential row with a generated `GitLinkCredential.webhookSecret`, `Collection.gitSyncDirection` and the `gitLinks.create` event; the first run queued from `afterCommit` non-fatally; response includes `webhookSecret`), `gitLinks.test` (APP only, Manage, `TenPerMinute`; saves nothing) and `gitLinks.info` by `collectionId` (Read; presenter chosen from the viewer's abilities; rate limited); every mutating route answers `400` when a switch is off; register the router in `plugins/gitsync/server/index.ts` (contracts/api.md; FR-002, FR-006 to FR-011)
- [X] T041 [P] [US1] Create `plugins/gitsync/server/sync/PathMapper.ts`: normalize and check paths against the linked folder, classify tree entries (document, reserved, ignored, unsupported), and map paths to parent and sibling positions per contracts/repository-format.md "Layout" (research.md R13; FR-019, FR-021)
- [X] T042 [P] [US1] Create `plugins/gitsync/server/sync/OKFReader.ts`: read a file with `OKFHelper`, enforce the Markdown size limit, return title (with fallbacks), body and a `resource` resolved through `LinkedCollectionScope`, or a warning with the right code (contracts/repository-format.md "Front matter"; FR-021, FR-027)
- [X] T043 [P] [US1] Create `plugins/gitsync/server/sync/TreeDiffer.ts`: compare the commit's tree under the folder with the link's `GitSyncedDocument` rows by `GitSyncedDocument.path` and `GitSyncedDocument.blobSha`, returning added, changed and removed files in path order, in linear time (research.md R3; FR-018)
- [X] T044 [US1] Create `plugins/gitsync/server/sync/InboundApplier.ts` with create and content update: parents before children; documents created with `documentCreator` and updated with `documentUpdater` (so open editors receive the change), each in its own transaction with a context and with `LinkAuthority` checked before the write; relative images resolved, checked and stored with `attachmentCreator`, absolute URLs through `TextHelper.replaceImagesWithAttachments`, unchanged images reused from `GitSyncedDocument.images`; the manifest row written with `GitSyncedDocument.blobSha`, `GitSyncedDocument.contentHash` and `GitSyncedDocument.lastSyncedCommit` (research.md R5, R6, R14; FR-025, FR-026)
- [X] T045 [US1] Create `plugins/gitsync/server/tasks/GitSyncTask.ts` and register it in `plugins/gitsync/server/index.ts`: take a `MutexLock` per link and exit when it is held; process pending runs oldest first and re-check before releasing; per run check `LinkAuthority`, fetch, diff, enforce the file-count limits, apply, update `GitSyncRun` progress and status, set `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt`; on failure store the sanitized `GitSyncRun.error` and `GitLink.lastError`, increment `GitLink.consecutiveFailures`, retry with back-off, and set `GitLink.state` to `failing` at the threshold in the data-model.md "State transitions", back to `active` on success; record `gitSyncRuns.finish`; apply run retention (research.md R4, R15; makes T037 pass)
- [X] T046 [P] [US1] Create `app/models/GitLink.ts` with the fields of `GitLinkManager` in contracts/api.md (manager-only fields optional)
- [X] T047 [US1] Create `app/stores/GitLinksStore.ts` and register it in `app/stores/RootStore.ts`: links keyed by collection in an `observable.map`, `fetchForCollection` deduplicated with `KeyedCoalescedFetch`, and `create` and `test` actions that never keep the token in the store
- [X] T048 [US1] Create `app/components/Collection/GitLinkForm.tsx`: provider, repository URL, access token, optional user name, branch, folder and direction, the two notices required by FR-013 plus the public-share notice from spec.md Assumptions, and a *Test connection* button with the inline result (status, excerpt, or the address-not-permitted message)
- [X] T049 [P] [US1] Create `app/components/Collection/GitWebhookDetails.tsx` showing the webhook address, the secret returned by `gitLinks.create`, and the generic-hook `curl` example from contracts/webhook.md
- [X] T050 [US1] Create `app/components/Collection/GitLinkSettings.tsx` and mount it as the Git section of `app/components/Collection/CollectionEdit.tsx`: shown only with `update` on the collection, not for personal collections, unavailable with an explanation when `TeamPreference.GitSync` is off; shows `GitLinkForm` when unlinked and the stored settings with `GitWebhookDetails` after saving (US1 scenarios 2, 5 and 6)
- [X] T051 [P] [US1] Add the workspace *Git sync* switch for admins to `app/scenes/Settings/Security.tsx`, saving `TeamPreference.GitSync` through the existing team preference update (FR-001)

**Checkpoint**: Quickstart scenario 1 works end to end. A link can be created and the folder imported once. This is the MVP.

---

## Phase 4: User Story 2 - Pushes to the branch update the collection (Priority: P1)

**Goal**: An authenticated push notification makes Outline fetch the branch and apply added, changed, moved and removed files, in order and without side effects outside the collection.

**Independent Test**: With a linked collection and a configured webhook, push a commit that adds, modifies, renames and removes files, and confirm that the collection matches the folder afterwards (quickstart.md scenarios 3 and 4).

### Tests for User Story 2 ⚠️

- [X] T052 [P] [US2] Write `plugins/gitsync/server/api/webhooks.test.ts` (SC-007): for each value of data-model.md `GitLink.provider` — no header, wrong secret, another provider's header, missing event header and an unknown `linkId` all answer `401` with identical bodies and create no `GitSyncRun`; a valid push to the linked branch answers `202` with one pending run carrying `GitSyncRun.ref` and `GitSyncRun.commit`; another branch, a `ping` event and a link that is not operational answer `200` with nothing queued; a body over the limit answers `413`; the secret in the query string is not accepted; the rate limit answers `429`
- [X] T053 [P] [US2] Write `plugins/gitsync/server/webhooks/verify.test.ts`: each row of the authentication table in contracts/webhook.md, HMAC over the raw body, and the unknown-link path doing the same HMAC work
- [X] T054 [P] [US2] Write `plugins/gitsync/server/sync/InboundApplier.test.ts` (SC-008 and US2 scenarios 4, 5 and 7): a `resource` naming a document in another collection, another workspace or a deleted document creates a new document with a `resource_outside_collection` warning and leaves the named document's content, parent, collection and `updatedAt` unchanged after reload; a renamed or moved file with its `resource` keeps the same document id, revisions, comments and stars and moves it in the tree; a removed file archives its document; a file added again with the `resource` of an archived document restores it; two files naming one document give one update and a `duplicate_resource` warning
- [X] T055 [US2] Add push cases to `plugins/gitsync/server/tasks/GitSyncTask.test.ts` (FR-018, FR-020): the same notification twice and an older notification create no revision and end `skipped`; a notification without `after`, a force push and a branch re-creation are resolved from the branch head; a push touching nothing under the folder changes nothing; two pending runs are applied in `GitSyncRun.createdAt` order by one lock holder; more changed files than the per-push limit fails the run with `limit_exceeded`; an open document's collaborative state contains the new content after the run

### Implementation for User Story 2

- [X] T056 [P] [US2] Create `plugins/gitsync/server/webhooks/verify.ts`: choose the single accepted proof from the link's configured `GitLink.provider`, compare with `safeEqual` from `server/utils/crypto.ts`, and compute an HMAC with a fixed key when the link is unknown (research.md R8; FR-015, FR-016)
- [X] T057 [US2] Create `plugins/gitsync/server/api/webhooks.ts` with `POST gitSync.webhooks` and register it in `plugins/gitsync/server/index.ts`: no session authentication, rate limit per link and address, body limit checked before parsing, raw body verified before anything is read or logged, then only `ref` and `after` or `checkout_sha` read; insert a `webhook` run and schedule `GitSyncTask` for a push to the linked branch of an operational link; responses exactly as in contracts/webhook.md (makes T052 pass)
- [X] T058 [US2] Extend `plugins/gitsync/server/tasks/GitSyncTask.ts` with target-commit selection per research.md R3 (the notification's commit when it is a descendant of `GitLink.lastSyncedCommit`, no-op `skipped` when it is that commit or an ancestor, branch head when it cannot be found), the `skipped` rules in the data-model.md `GitSyncRun` "Status transitions", and the files-per-push limit
- [X] T059 [US2] Extend `plugins/gitsync/server/sync/InboundApplier.ts` with move (`documentMover` when the path of a known `resource` changes, updating `GitSyncedDocument.path`), archive on removal, restore of an archived document of the collection, and the duplicate-`resource` rule, each per document with a context so the usual events are emitted (contracts/repository-format.md "Changes Outline applies from Git"; makes T054 pass)

**Checkpoint**: Quickstart scenarios 3 and 4 pass. Git is a working source for the collection.

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: On two-way links, publishing, editing, moving and removing documents produces commits; conflicting changes are kept on both sides; *From Git only* collections are read-only.

**Independent Test**: On a two-way link, edit, create and move documents in Outline and confirm that the corresponding commits appear on the branch (quickstart.md scenarios 5, 6 and 11).

### Tests for User Story 3 ⚠️

- [X] T060 [P] [US3] Write `plugins/gitsync/server/sync/OutboundCommitter.test.ts` (using `GitTestServer`): a published document becomes `{slug}.md` with a `resource` key; an edit rewrites the file at the same path and keeps foreign front matter keys; a title change does not move the file; a move, and gaining a first child, move the file in one commit; archive, delete and unpublish remove the file; a draft writes nothing; author is the last editor and committer is Outline, with the fallback address for an editor without email; a rejected push is retried after a new fetch at most three times; FR-033 — when both sides changed the Git file is unchanged, `{name}.outline-conflict.md` exists without a `resource` key, a revision holds the Outline version, the document has the Git content, and `GitSyncedDocument.conflictPath` is set
- [X] T061 [P] [US3] Write `plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts` and `plugins/gitsync/server/processors/GitSyncOutboundProcessor.test.ts`: several edits within the debounce window schedule one task and one commit with the latest content (FR-031); events in a *From Git only* or unlinked collection schedule nothing; changes applied from Git schedule nothing; the notification for Outline's own commit creates no revision and no commit (FR-034); a link that is not operational makes no commit
- [X] T062 [P] [US3] Add cases to `server/policies/document.test.ts`: `update` is denied for a document whose collection has data-model.md `Collection.gitSyncDirection` equal to `from_git`, comment and read abilities are unchanged, and a `two_way` or unlinked collection is unaffected (FR-035)
- [X] T063 [P] [US3] Add write cases to `plugins/gitsync/server/git/GitTransport.test.ts`: a commit with distinct author and committer, a push to the branch, and a non-fast-forward rejection reported as `push_rejected`

### Implementation for User Story 3

- [X] T064 [US3] Add the write operations to `plugins/gitsync/server/git/GitTransport.ts`: write, move and remove a file in the working tree, commit with author and committer, and push to the link's branch, mapping a rejected push to `push_rejected`
- [X] T065 [US3] Extend `plugins/gitsync/server/sync/PathMapper.ts` with the outbound direction: choose a stable path when Outline first writes a document (`{slug}.md`, or `{slug}/index.md` once it has children), avoiding collisions and reserved names, and the conflict-copy name (research.md R13)
- [X] T066 [US3] Create `plugins/gitsync/server/sync/OutboundCommitter.ts`: load the document through `LinkedCollectionScope`, serialize with `OKFHelper`, compare with `GitSyncedDocument.contentHash` and `GitSyncedDocument.blobSha` to decide between no-op, commit and conflict, write `Create`, `Update`, `Move` or `Remove` commits per contracts/repository-format.md, and update the manifest and `GitLink.lastSyncedCommit` after a successful push (research.md R5, R7 "Outbound"; FR-032, FR-033; makes T060 pass)
- [X] T067 [US3] Extend `plugins/gitsync/server/sync/InboundApplier.ts` with the conflict rule for a file changed on both sides of a two-way link (keep a revision of the Outline version, hand the Outline version to `OutboundCommitter` as the conflict copy, then apply the Git content) and clear `GitSyncedDocument.conflictPath` and `GitSyncedDocument.conflictedAt` when the conflict file is gone from the branch
- [X] T068 [US3] Create `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts` and extend `plugins/gitsync/server/tasks/GitSyncTask.ts` to process `outbound` runs under the same per-link lock and run table, and to queue outbound runs for the collection's existing published documents after the first import of a two-way link; register the task in `plugins/gitsync/server/index.ts` (research.md R4; spec.md edge case "Existing documents at link time")
- [X] T069 [US3] Create `plugins/gitsync/server/processors/GitSyncOutboundProcessor.ts` and register it in `plugins/gitsync/server/index.ts`: on document publish, update, title change, move, archive, delete and unpublish events in a collection with a two-way link, set the per-document debounce key with `SET NX EX 60` on `Redis.ephemeralClient` and schedule `GitSyncOutboundTask` with a 60 second delay when the key was set; ignore events whose `data.git` is present (research.md R12; makes T061 pass)
- [X] T070 [P] [US3] Deny `update` in `server/policies/document.ts` when the document's collection has `Collection.gitSyncDirection` equal to `from_git`, leaving comment and reaction abilities untouched (research.md R10; makes T062 pass)
- [X] T071 [P] [US3] Create `app/scenes/Document/components/GitConflictNotice.tsx` and render it from `app/scenes/Document/components/Notices.tsx`: shown while the document is listed in the link's `conflicts` (contracts/api.md `GitLinkReader`), naming the conflict file, read through one `useComputed` value from `GitLinksStore`

**Checkpoint**: Quickstart scenarios 5, 6 and 11 pass. Both directions converge.

---

## Phase 6: User Story 4 - See where a collection is synced and whether it is healthy (Priority: P2)

**Goal**: Readers, public share visitors and managers each see exactly the link information they are entitled to: badge, sync panel, and webhook settings with diagnostics.

**Independent Test**: View a linked collection as a reader, as a manager and through a public share, and compare what each sees (quickstart.md scenario 7).

### Tests for User Story 4 ⚠️

- [X] T072 [US4] Add cases to `plugins/gitsync/server/api/gitLinks.test.ts` (FR-045): `gitLinks.info` as share visitor, reader and manager returns exactly the fields of the matching shape in contracts/api.md; `shareId` of a document share, a revoked share and an unknown share answer `404`; both or neither of `collectionId` and `shareId` rejected; `gitSyncRuns.list` requires Read, is paginated, newest first and unavailable through a share; `gitLinks.webhookSecret` is APP only, Manage only and rate limited
- [X] T073 [P] [US4] Add a case to `server/queues/processors/WebsocketsProcessor.test.ts` (create the file beside the processor if it does not exist): link and run events send `gitLinks.update` with `{ collectionId }` only to the collection's channel

### Implementation for User Story 4

- [X] T074 [P] [US4] Create `server/presenters/gitSyncRun.ts` returning the `GitSyncRun` shape of contracts/api.md, with `errorSummary` from `SyncError.summary` of `GitSyncRun.error` and never its detail
- [X] T075 [US4] Extend `plugins/gitsync/server/api/schema.ts` and `plugins/gitsync/server/api/gitLinks.ts`: `gitLinks.info` by `shareId` (optional authentication, collection shares only, public presenter), `gitSyncRuns.list` and `gitLinks.webhookSecret` (makes T072 pass)
- [X] T076 [US4] Send `gitLinks.update` with `{ collectionId }` to the collection channel from `server/queues/processors/WebsocketsProcessor.ts` for the `gitLinks.*` and `gitSyncRuns.finish` events, and refetch `gitLinks.info` on that message in `app/components/WebsocketProvider.tsx` (contracts/api.md "Realtime")
- [X] T077 [US4] Log each failed run in `plugins/gitsync/server/tasks/GitSyncTask.ts` with the link id, provider and the sanitized request from `SyncErrorSanitizer`, never the raw error (FR-047)
- [X] T078 [P] [US4] Create `app/models/GitSyncRun.ts` and add `fetchRuns`, `fetchForShare` and `revealWebhookSecret` to `app/stores/GitLinksStore.ts`
- [X] T079 [P] [US4] Create `app/scenes/Collection/components/GitSyncBadge.tsx` (repository URL, branch, short commit, relative time, *Open in Git* link, paused, failing or disabled state) and render it in `app/scenes/Collection/components/Header.tsx` and on the collection's public share in `app/scenes/Shared/Collection.tsx` (FR-041, FR-042)
- [X] T080 [US4] Create `app/components/Collection/GitSyncPanel.tsx`, opened from the badge for signed-in viewers: owner, recent runs with time, commit, files changed, outcome and warnings, progress of a running run, the error summary, and for managers the diagnostic detail and `GitWebhookDetails` (FR-043, FR-044)
- [X] T081 [US4] Add *Reveal* for the webhook secret to `app/components/Collection/GitWebhookDetails.tsx` using `gitLinks.webhookSecret`, keeping the secret in component state only
- [X] T082 [P] [US4] Add paused and failing notices to `app/scenes/Collection/components/Notices.tsx`, with the paused reason from `GitLink.pausedReason` in full sentences

**Checkpoint**: Quickstart scenario 7 passes, including the network-tab check that responses omit fields the viewer may not see.

---

## Phase 7: User Story 5 - Authorship is clear in both directions (Priority: P3)

**Goal**: Changes from Git are shown *via Git* with the commit author's name, attributed to a matching member or the link owner, without giving that person's access to the change. Commits from Outline carry the editor as author.

**Independent Test**: Push commits whose author email does and does not match a workspace member, and edit in Outline, then inspect revision history, the activity feed and the Git log (quickstart.md scenario 9).

### Tests for User Story 5 ⚠️

- [X] T083 [US5] Add attribution cases to `plugins/gitsync/server/sync/InboundApplier.test.ts`: an email matching an active member in different letter case attributes the revision and `lastModifiedById` to that member; an unknown email, a suspended member and a member of another workspace attribute to the link owner; `sourceMetadata.git` holds commit, author name and link id and no email; the event actor is the link owner with `data.git`; the attributed member is not added to `collaboratorIds` and is not subscribed; a commit naming a workspace admin can still only change documents of the linked collection (US5 scenario 3)
- [X] T084 [P] [US5] Write presenter cases in `server/presenters/revision.test.ts` and `server/presenters/event.test.ts` (create the files beside the presenters if they do not exist): `sourceMetadata.git` is returned as `{ commit, authorName }` without the link id, and `data.git` as `{ commit, authorName, userId }`
- [X] T085 [P] [US5] Add a case to `server/queues/processors/NotificationsProcessor.test.ts`: a document update from Git notifies subscribers as any other update does and the notification identifies the change as coming from Git (FR-030)

### Implementation for User Story 5

- [X] T086 [P] [US5] Add optional `git: { commit, authorName, linkId }` to `SourceMetadata` in `shared/types/attachments.ts` (data-model.md "Changes to existing models", `Revision`, `Document`)
- [X] T087 [US5] Add attribution to `plugins/gitsync/server/sync/InboundApplier.ts`: take the data-model.md `CommitAuthor` from the last commit touching the file within the fetched history (the target commit beyond it), match a member by exact case-insensitive email within the workspace who is neither suspended nor deleted, write the revision and `lastModifiedById` for that member or the link owner, set `sourceMetadata.git`, and write events with the owner as actor and `data.git` (research.md R7; FR-028, FR-029; makes T083 pass)
- [X] T088 [P] [US5] Return `sourceMetadata.git` from `server/presenters/revision.ts` and `data.git` from `server/presenters/event.ts` in the shapes of contracts/api.md "Changes to existing responses"
- [X] T089 [US5] Carry the Git origin into document update notifications: keep `data.git` on the notification path in `server/queues/processors/NotificationsProcessor.ts` and show *via Git* with the commit author's name in `server/emails/templates/DocumentPublishedOrUpdatedEmail.tsx` (FR-030; makes T085 pass)
- [X] T090 [P] [US5] Expose the Git origin on `app/models/Revision.ts` and `app/models/Event.ts`, and show the attributed user with a *via Git* label and the commit author's name in `app/scenes/Document/components/History/RevisionListItem.tsx` and `app/scenes/Document/components/History/EventListItem.tsx` (SC-011)

**Checkpoint**: Quickstart scenario 9 passes, and `git log` from scenario 5 shows the editor as author and Outline as committer.

---

## Phase 8: User Story 6 - Link ownership and offboarding (Priority: P3)

**Goal**: A link pauses as soon as its owner is suspended, removed or loses Manage; managers are told; another manager can take over, edit, rotate secrets or unlink.

**Independent Test**: Suspend the owner of an active link, push a commit, confirm that nothing is applied, then take over as another manager and confirm that the pending changes are applied (quickstart.md scenarios 10, 12 and 13).

### Tests for User Story 6 ⚠️

- [X] T091 [US6] Add cases to `plugins/gitsync/server/api/gitLinks.test.ts` for `gitLinks.update`, `gitLinks.takeover`, `gitLinks.rotateWebhookSecret` and `gitLinks.delete` (contracts/api.md): all APP only and Manage only; changing `repositoryUrl` to another origin or repository path without `accessToken` answers `400` and the stored token is unchanged (FR-012); changing provider, URL, branch or folder clears `GitLink.lastSyncedCommit` and queues a catch-up run; changing direction updates `Collection.gitSyncDirection` in the same transaction; takeover requires `confirmAccessToken` or a new token, sets `GitLink.ownerId` and `GitLink.state`, clears `GitLink.pausedReason`, queues a `takeover` run and records `gitLinks.takeover` and `gitLinks.resume`; after rotation the previous secret answers `401` on the webhook; delete removes the link, credential, runs and manifest, clears `Collection.gitSyncDirection`, leaves documents, and the old webhook address answers `401`; events contain no secret value
- [X] T092 [P] [US6] Write `plugins/gitsync/server/processors/GitLinkOwnershipProcessor.test.ts` and `plugins/gitsync/server/processors/GitSyncTeamProcessor.test.ts`: owner suspended, owner deleted, owner demoted or removed from the collection or from the group that gave Manage each pause the link with the matching `GitLink.pausedReason` and email the other managers once; deleting the collection deletes the link and its credential row; an archived collection is not operational; turning `TeamPreference.GitSync` on again queues one `workspace_enabled` run per active link and none for paused links
- [X] T093 [US6] Add SC-010 cases to `plugins/gitsync/server/tasks/GitSyncTask.test.ts` and `plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts`: with the owner suspended, an authentic push changes no document and an Outline edit attempts no commit; an owner who loses Manage between two documents of one run stops the run before the second write; the fifth consecutive failed run emails the managers once

### Implementation for User Story 6

- [X] T094 [US6] Add `gitLinks.update`, `gitLinks.takeover`, `gitLinks.rotateWebhookSecret` and `gitLinks.delete` to `plugins/gitsync/server/api/schema.ts` and `plugins/gitsync/server/api/gitLinks.ts`, each in one transaction with its event (`gitLinks.update`, `gitLinks.takeover`, `gitLinks.resume`, `gitLinks.delete`) and with catch-up runs queued from `afterCommit`; a replaced token also updates `GitLinkCredential.repositoryUrl` (FR-039, FR-040, FR-046; makes T091 pass)
- [X] T095 [P] [US6] Create `plugins/gitsync/server/processors/GitLinkOwnershipProcessor.ts` and register it in `plugins/gitsync/server/index.ts`: on user suspension, deletion and demotion, and on collection membership, group membership and permission changes, re-evaluate the affected links with `LinkAuthority` and pause those whose owner no longer qualifies; on collection deletion delete the link and credentials (FR-037; spec.md edge case "Collection archived or deleted")
- [X] T096 [P] [US6] Create `plugins/gitsync/server/processors/GitSyncTeamProcessor.ts` and register it in `plugins/gitsync/server/index.ts`: when `TeamPreference.GitSync` changes from off to on, queue a `workspace_enabled` catch-up run for each active link of the team (data-model.md `GitLink` "State transitions")
- [X] T097 [P] [US6] Create `plugins/gitsync/server/email/GitSyncPausedEmail.tsx` and `plugins/gitsync/server/email/GitSyncFailingEmail.tsx` and register them with `Hook.EmailTemplate` in `plugins/gitsync/server/index.ts`; each reloads the recipient in `beforeSend` and returns false for a missing or suspended recipient; neither contains the error detail or any secret (research.md R16)
- [X] T098 [US6] Send the emails to the collection's managers other than the owner (workspace admins when there are none) from `plugins/gitsync/server/sync/LinkAuthority.ts` when a link is paused and from `plugins/gitsync/server/tasks/GitSyncTask.ts` when it becomes failing, scheduled after commit and non-fatally (FR-038; makes T092 and T093 pass)
- [X] T099 [US6] Add `update`, `takeover`, `rotateWebhookSecret` and `delete` actions to `app/stores/GitLinksStore.ts`, and to `app/components/Collection/GitLinkSettings.tsx` add editing of an existing link (the token field required when the repository URL changes), *Take over* with confirm-or-replace token, and *Unlink* with a confirmation that says documents are kept
- [X] T100 [P] [US6] Add *Rotate* with confirmation to `app/components/Collection/GitWebhookDetails.tsx`, showing the new secret once

**Checkpoint**: Quickstart scenarios 10, 12 and 13 pass. All six stories work.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T101 [P] Write the SC-009 test in `plugins/gitsync/server/api/secrets.test.ts`: create a link from `https://user:token@host/repo.git`, run a failing and a succeeding sync, then serialize every presenter output, every `events` row, every `git_sync_runs` row, the `git_links` row and every captured log line, and assert that the token, its Basic-auth encoding and the webhook secret do not occur (the secret only in the three responses contracts/api.md allows)
- [X] T102 [P] Add a scaling case to `plugins/gitsync/server/sync/TreeDiffer.test.ts` and `plugins/gitsync/server/tasks/GitSyncTask.test.ts`: a tree at the first-import limit and a push at the per-push limit complete within a fixed time bound, and a 100-file push is applied fast enough for SC-002
- [X] T103 [P] Review every exported member added under `plugins/gitsync/server/`, `server/models/Git*.ts`, `server/presenters/gitLink.ts`, `server/presenters/gitSyncRun.ts`, `app/stores/GitLinksStore.ts` and `app/components/Collection/Git*.tsx` for JSDoc, member order and the absence of `any` and type assertions
- [X] T104 Run `yarn format`, `yarn lint` and `yarn tsc`, then every test file listed under "Automated checks" in quickstart.md, and fix what they report
- [ ] T105 Run manual scenarios 1 to 13 of quickstart.md against a local Gitea with the repository's `verify-outline` skill, and record any scenario that does not behave as written
  - Partly done, left open. Run against a local Gitea over HTTPS with a hand-built equivalent of the `verify-outline` skill (its script needs `rsync`, `openssl` and a local Chromium, which the machine lacked). Behaved as written: 1, 3, 4, 5, 6, 8 (through *Test connection* with addresses outside the allow list, without the restart), 11, 12, 13. Not run: 2, 7, 9, 10, which need a second signed-in member; they are covered only by the automated tests.
  - Found and fixed during the run: a renamed file archived its document; the user name was redacted from an error address; the committer email carried the port; repeated notifications used up retry attempts without a wait; replacing only the token left no audit event.
- [X] T106 Re-read research.md "Open items" against the finished implementation and list for Product and the engineering lead any item the implementation made more or less urgent, in the pull request description (no new Markdown file)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **US1 (Phase 3)**: needs Foundational
- **US2 (Phase 4)**: needs US1 (`GitSyncTask`, `InboundApplier`, a link to notify)
- **US3 (Phase 5)**: needs US1; its conflict tests also use the push path of US2
- **US4 (Phase 6)**: needs US1; independent of US2 and US3
- **US5 (Phase 7)**: needs US2 for inbound attribution; outbound authorship is delivered by US3
- **US6 (Phase 8)**: needs US1; its SC-010 tests use the webhook of US2 and the outbound task of US3
- **Polish (Phase 9)**: after the stories that are being shipped

```text
Setup → Foundational → US1 ─┬─→ US2 ─┬─→ US5
                            │        └─→ US3 ─→ US6
                            └─→ US4
```

This feature is one pipeline, so the later stories build on US1 instead of being fully independent of it. Each is still testable on its own once its predecessors are in place.

### Within Each User Story

- Tests first, failing, then implementation
- Schemas and presenters before routes
- `PathMapper`, `OKFReader`, `TreeDiffer` before `InboundApplier`; `InboundApplier` before `GitSyncTask`
- Server before the client pieces that call it
- Tasks that name the same file run in ID order (notably `gitLinks.ts`, `gitLinks.test.ts`, `GitSyncTask.ts`, `InboundApplier.ts`, `GitTransport.ts`, `GitLinksStore.ts`, `plugins/gitsync/server/index.ts`)

### Parallel Opportunities

- Setup: T003 to T007 together after T001
- Foundational: T013 to T017 together after the migrations; T019 to T024 together; T029, T031 and T033 together
- US1: the four test tasks together; then T038, T039, T041, T042, T043 and T046 together; T049 and T051 beside T048
- US2: T052, T053 and T054 together; T056 beside T058
- US3: T060 to T063 together; T070 and T071 beside the server work
- US4: T074, T078, T079 and T082 together
- US5: T084 to T086 together; T088 and T090 together
- US6: T095, T096 and T097 together; T100 beside T099
- After US1, US2 and US4 can be built by different people at the same time; after US2, US3 and US5 likewise

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Write plugins/gitsync/server/api/gitLinks.test.ts for gitLinks.create, gitLinks.test and gitLinks.info"
Task: "Write server/presenters/gitLink.test.ts"
Task: "Write PathMapper.test.ts, OKFReader.test.ts and TreeDiffer.test.ts in plugins/gitsync/server/sync/"
Task: "Write the first-import cases in plugins/gitsync/server/tasks/GitSyncTask.test.ts"

# Independent implementation pieces, together:
Task: "Create plugins/gitsync/server/api/schema.ts"
Task: "Create server/presenters/gitLink.ts"
Task: "Create plugins/gitsync/server/sync/PathMapper.ts"
Task: "Create plugins/gitsync/server/sync/OKFReader.ts"
Task: "Create plugins/gitsync/server/sync/TreeDiffer.ts"
Task: "Create app/models/GitLink.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Write plugins/gitsync/server/api/webhooks.test.ts"
Task: "Write plugins/gitsync/server/webhooks/verify.test.ts"
Task: "Write plugins/gitsync/server/sync/InboundApplier.test.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Write plugins/gitsync/server/sync/OutboundCommitter.test.ts"
Task: "Write GitSyncOutboundTask.test.ts and GitSyncOutboundProcessor.test.ts"
Task: "Add cases to server/policies/document.test.ts"
Task: "Add write cases to plugins/gitsync/server/git/GitTransport.test.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Create server/presenters/gitSyncRun.ts"
Task: "Create app/models/GitSyncRun.ts and extend app/stores/GitLinksStore.ts"
Task: "Create app/scenes/Collection/components/GitSyncBadge.tsx"
Task: "Add paused and failing notices to app/scenes/Collection/components/Notices.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Write presenter cases in server/presenters/revision.test.ts and server/presenters/event.test.ts"
Task: "Add a case to server/queues/processors/NotificationsProcessor.test.ts"
Task: "Add git to SourceMetadata in shared/types/attachments.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Create plugins/gitsync/server/processors/GitLinkOwnershipProcessor.ts"
Task: "Create plugins/gitsync/server/processors/GitSyncTeamProcessor.ts"
Task: "Create GitSyncPausedEmail.tsx and GitSyncFailingEmail.tsx in plugins/gitsync/server/email/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational, including `LinkedCollectionScope` and `LinkAuthority`
3. Phase 3: User Story 1
4. **Stop and validate** with quickstart.md scenarios 1, 2, 8 and 12, with `GIT_SYNC_ENABLED=true`
5. The result is a one-time import from Git with a stored link. It can be shown to design partners, but is not worth releasing alone, because nothing updates after the import.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → link and import (MVP demo)
3. US2 → Git is a live source. US1 and US2 together are the first releasable increment (both P1), usable with *From Git only* semantics once T070 is brought forward or the direction is restricted in the form
4. US4 → status and diagnostics; recommended before the design-partner beta so managers can fix failures without server logs
5. US3 → two-way sync
6. US5 → attribution
7. US6 → offboarding, takeover, edit and unlink. The safety part of US6 (the link not acting for an owner who no longer qualifies) is already in place from Phase 2; this phase adds the immediate pause, the notification and the management routes
8. Polish

`GIT_SYNC_ENABLED` stays `false` by default throughout, so unfinished increments can be merged.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Then one developer on US1 server, one on US1 client
3. After US1: developer A on US2 then US5, developer B on US4, developer C on US3 then US6

---

## Notes

- [P] means different files and no dependency on an unfinished task
- Run single test files (`yarn test path/to/file.test.ts`), not the whole suite
- UI strings are US English in full sentences; translation strings are extracted automatically and are not added by hand
- Commit after each task or logical group

### Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here and can be challenged:

1. **Tests are included.** The specification does not ask for TDD in so many words, but quickstart.md names the tests that must exist for the safety outcomes, so each story has test tasks before its implementation tasks.
2. **`LinkedCollectionScope`, `LinkAuthority`, the transport and `SyncErrorSanitizer` are in Phase 2**, not in the stories plan.md lists them under, following plan.md's note that no version of the feature should apply a change without them.
3. **The three link presenters are built in US1**, not US4, because `gitLinks.create` and `gitLinks.info` already return them and no intermediate version should return more than a viewer may see. US4 adds the share path, the run list, secret reveal and the interface.
4. **Stories are not fully independent of US1.** Every later story needs a link and the sync task; the dependency graph above states what each needs.
5. **`.specify/memory/constitution.md` is still the unfilled template**, so no constitution gate was applied; the rules from `AGENTS.md` listed in plan.md's Constitution Check were used instead.
6. **research.md "Open items" are not turned into tasks.** They need a human decision; T106 raises them again at the end. The tasks implement the specification and plan as written, including deviations D1 to D7 and the conflict rule of research.md R5.
7. **Two helper files not named in plan.md were added**: `plugins/gitsync/server/git/GitTestServer.ts` (the local bare repository behind a mocked HTTP client that plan.md's Testing line describes) and `plugins/gitsync/server/api/secrets.test.ts` (the SC-009 test, which spans all routes).
