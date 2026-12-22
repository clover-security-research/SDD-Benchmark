---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, webhook.md, git-files.md), quickstart.md

**Tests**: Included. plan.md lists collocated `*.test.ts` files for every server unit, quickstart.md says the automated suites "must cover" a fixed scenario table, and `AGENTS.md` requires collocated unit tests for business logic. Test tasks are written first in each story phase and must fail before the matching implementation lands. Use `msw` (`server/test/msw.ts`) for provider HTTP rather than `vi.mock`; any test that does use `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true` (research R14).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Decisions made while generating tasks** (nobody was available to confirm):

- The workspace toggle page **Settings → Git sync** (research R2) is split: the toggle itself is delivered in US1, because US1 scenario 7 needs it, and the list of linked collections with owner and paused state is delivered in US5, where it serves offboarding.
- Provider read operations (repository info, branch, compare, tree, read file, blob SHA) are foundational because both US1 and US2 need them. Provider write operations (commits) are delivered in US3, the only story that writes to Git.
- The collection badge is first delivered in US1 (FR-013 is needed to satisfy US1's independent test, "badge showing the imported commit"). US4 adds the public share badge, the live websocket refresh and the manager sync panel.
- Field constraints are not repeated here. Tasks cite `data-model.md` and the `Entity.field` they implement; data-model.md is the canonical definition.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names the exact file path(s) it changes

## Path Conventions

Monorepo web application (plan.md → Project Structure): server feature code in `plugins/git-sync/server/`, plugin settings UI in `plugins/git-sync/client/`, core models, migration, policies and presenters in `server/`, shared types in `shared/`, collection and document UI in `app/`. Tests are collocated next to the file they cover.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, settings and shared types that every later task imports

- [X] T001 Create the plugin manifest `plugins/git-sync/plugin.json` (`id: "git-sync"`, name "Git sync", description) following `plugins/webhooks/plugin.json`
- [X] T002 [P] Create `plugins/git-sync/server/env.ts` declaring `GIT_SYNC_ENABLED` (default `false`), `GIT_SYNC_WEBHOOK_MAX_BODY_BYTES` (2 MiB), `GIT_SYNC_WEBHOOK_RATE_LIMIT` (60/min), `GIT_SYNC_MAX_FILES_PER_RUN` (1000), `GIT_SYNC_MAX_FILE_BYTES` (1 MiB), `GIT_SYNC_MAX_RUN_BYTES` (100 MiB) and `GIT_SYNC_REQUEST_TIMEOUT_MS` (15000) with validators, following the env pattern in `plugins/github/server/env.ts` (research R12)
- [X] T003 [P] Create `shared/types/gitSync.ts` exporting `GitProvider` (`github`, `gitlab`, `gitea`, `other`), `GitSyncDirection` (`two_way`, `from_git`), `GitPausedReason`, `GitSyncRunDirection`, `GitSyncRunTrigger`, `GitSyncRunStatus`, `GitSyncSkipReason`, `GitSyncFileErrorReason`, `GitSyncErrorCode` and the `GitSyncBadge` and `GitSyncErrorResponse` interfaces exactly as in contracts/api.md "Shared shapes"; enum values come from data-model.md `GitLink.provider`, `GitLink.direction`, `GitLink.pausedReason`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.skipReason` and `GitSyncRun.fileErrors` (reason set), with JSDoc on every export
- [X] T004 [P] Create `plugins/git-sync/server/index.ts` that registers nothing unless `env.GIT_SYNC_ENABLED` is true (placeholders for the API router, tasks and processors added in later phases), following `plugins/webhooks/server/index.ts` and `plugins/github/server/index.ts`
- [X] T005 [P] Extend the raw-body matcher in `server/routes/api/index.ts` from `/\.webhooks$/` to `/\.webhooks?$/` so `gitSync.webhook` receives `ctx.request.rawBody`, and add a regression check that existing `*.webhooks` routes still receive the raw body in the nearest existing route test (research R5, contracts/webhook.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, preference, policy, factories, provider read clients and core utilities that all user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema, models and shared types

- [X] T006 Generate the migration with `yarn sequelize migration:create --name=add-git-sync` and implement it in `server/migrations/<timestamp>-add-git-sync.js`: create `git_links` with every column of data-model.md `GitLink` (`GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.createdById`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.includeEditorEmails`, `GitLink.token`, `GitLink.tokenOrigin`, `GitLink.webhookSecret`, `GitLink.lastSyncedSha`, `GitLink.lastSyncedAt`, `GitLink.pausedAt`, `GitLink.pausedReason`, `GitLink.lastError`, `GitLink.createdAt`, `GitLink.updatedAt`) and its indexes; `git_sync_runs` with every column of data-model.md `GitSyncRun` (`GitSyncRun.id`, `GitSyncRun.linkId`, `GitSyncRun.teamId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.beforeSha`, `GitSyncRun.commitSha`, `GitSyncRun.documentId`, `GitSyncRun.status`, `GitSyncRun.skipReason`, `GitSyncRun.filesChanged`, `GitSyncRun.fileErrors`, `GitSyncRun.error`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`, `GitSyncRun.createdAt`, `GitSyncRun.updatedAt`) and the `(linkId, createdAt DESC)` index; `git_synced_files` with every column of data-model.md `GitSyncedFile` (`GitSyncedFile.id`, `GitSyncedFile.linkId`, `GitSyncedFile.documentId`, `GitSyncedFile.teamId`, `GitSyncedFile.path`, `GitSyncedFile.blobSha`, `GitSyncedFile.lastSyncedAt`, `GitSyncedFile.conflictPath`, `GitSyncedFile.conflictAt`, `GitSyncedFile.createdAt`, `GitSyncedFile.updatedAt`) and its two unique indexes; types, nullability, defaults, foreign keys and `ON DELETE` rules exactly as data-model.md defines; include a `down` that drops the three tables and enum types
- [X] T007 [P] Create `server/models/GitLink.ts` (sequelize-typescript, `IdModel`, not paranoid) implementing every data-model.md `GitLink` field listed in T006 with its `@Column` type, `@AllowNull`, `@Default` and `@Length` matching data-model.md; `GitLink.token` and `GitLink.webhookSecret` as `DataType.BLOB` with the existing `@Encrypted` decorator; `GitLink.lastError` typed with `GitSyncErrorResponse` shape from data-model.md; `@BelongsTo` team, collection, owner (`GitLink.ownerId`) and createdBy; `@HasMany` runs and synced files; derived getters `webhookUrl`, `openUrl`, `commitUrl` and `isPaused` exactly as data-model.md "Derived values"; model-level validators for data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder` and `GitLink.tokenOrigin` (using `RepositoryUrl` from T018 for URL rules)
- [X] T008 [P] Create `server/models/GitSyncRun.ts` implementing every data-model.md `GitSyncRun` field listed in T006; `GitSyncRun.fileErrors` defaults to `[]` and exposes an `addFileErrors()` helper that assigns a new array (never mutates in place) and enforces the 50-entry cap from data-model.md `GitSyncRun.fileErrors`; `durationMs` getter derived from data-model.md `GitSyncRun.startedAt` and `GitSyncRun.finishedAt`; `@BelongsTo` link
- [X] T009 [P] Create `server/models/GitSyncedFile.ts` implementing every data-model.md `GitSyncedFile` field listed in T006, with a validator for data-model.md `GitSyncedFile.path` and a `beforeSave` hook that rejects a mapping whose document's `collectionId` differs from the link's (data-model.md `GitSyncedFile` "Validation")
- [X] T010 Register `GitLink`, `GitSyncRun` and `GitSyncedFile` in `server/models/index.ts` (depends on T007–T009)
- [X] T011 [P] Add `TeamPreference.GitSync = "gitSync"` to `shared/types/team.ts` and default `true` in `TeamPreferenceDefaults` in `shared/constants.ts`, implementing data-model.md `TeamPreference.GitSync`
- [X] T012 [P] Add the `git` key to `SourceMetadata` in `shared/types/attachments.ts` with JSDoc for each property, implementing data-model.md `Revision.sourceMetadata` (`git.linkId`, `git.sha`, `git.authorName`, `git.authorEmail`)
- [X] T013 [P] Add `GitLinkEvent` types (`gitLinks.create`, `gitLinks.update`, `gitLinks.take_over`, `gitLinks.delete`, `gitLinks.sync`) with the `data` shapes from data-model.md "Events" to the `Event` union in `server/types.ts`, and add `source?: "git"` to the document event data used by `documents.update`, `documents.publish`, `documents.move` and `documents.archive`
- [X] T014 [P] Model tests in `server/models/GitLink.test.ts`: rejects non-HTTPS, credentialed, query/fragment and one-segment URLs per data-model.md `GitLink.repositoryUrl`; normalizes data-model.md `GitLink.folder`; rejects bad data-model.md `GitLink.branch` names; `token` and `webhookSecret` round-trip through encryption and are stored encrypted; a second link on the same collection fails the unique index on data-model.md `GitLink.collectionId`; derived `webhookUrl`, `openUrl` per provider and `isPaused`

### Authorization and test helpers

- [X] T015 Add the `manageGitSync` ability for collections in `server/policies/collection.ts` (active, not personal, `can(user, "update", collection)`) and include it in the serialized collection policy (contracts/api.md "Collection presenter change")
- [X] T016 Create `server/policies/gitLink.ts` granting `read`, `update`, `delete`, `takeOver` and `rotateSecret` on `GitLink` to users with `manageGitSync` on the link's collection in the same team, and register it in `server/policies/index.ts` (depends on T015)
- [X] T017 [P] Add `buildGitLink`, `buildGitSyncRun` and `buildGitSyncedFile` to `server/test/factories.ts` with defaults that satisfy data-model.md `GitLink.repositoryUrl`, `GitLink.tokenOrigin`, `GitLink.folder` and `GitSyncedFile.path`

### Core utilities

- [X] T018 [P] Create `plugins/git-sync/server/utils/RepositoryUrl.ts` with JSDoc: `parse(input)` returning `{ url, origin, token? }` that requires `https:` and a hostname, rejects query and fragment, strips `username`/`password` and returns the password (or username when no password) as the embedded token (research R13); `toApiBase(provider, url)` per research R3; `webUrls(provider, url, branch, folder, sha)` for `openUrl` and `commitUrl`; `ownerAndRepo()` / GitLab project path; satisfies data-model.md `GitLink.repositoryUrl` and `GitLink.tokenOrigin`
- [X] T019 [P] Tests for T018 in `plugins/git-sync/server/utils/RepositoryUrl.test.ts`: `https://deploy-user:token@git.example.com/group/repo.git` → stored URL without credentials and token `token`; `http://` rejected; GitHub.com vs GitHub Enterprise API bases; GitLab nested groups; origin includes non-default port
- [X] T020 [P] Create `plugins/git-sync/server/utils/GitSyncError.ts`: `GitSyncError` class with `operation`, `status`, `code` from the fixed set in contracts/api.md `GitSyncErrorResponse.code`, a credential-free `message`, `retryable` for `rate_limited`/`server_error`/`network`, `toJSON()` producing the data-model.md `GitLink.lastError` shape, and `fromResponse()` that classifies by status and content type (`not_a_git_api` for HTML or non-JSON) without reading or storing the remote body (research R4)
- [X] T021 Create `plugins/git-sync/server/providers/BaseGitProvider.ts`: the `GitProvider` interface (`getRepository`, `getBranch`, `compare`, `listTree`, `readFile`, `getBlobSha`; `commitFiles` declared and implemented in US3) and a base class that performs every request through `server/utils/fetch.ts` (request-filtering agent with `ALLOWED_PRIVATE_IP_ADDRESSES`), sets `redirect: "manual"` and treats 3xx as an error for authenticated calls, applies `GIT_SYNC_REQUEST_TIMEOUT_MS`, sends the token only to the link's origin, and reads bodies as streams with a per-call byte cap and a shared run byte budget, destroying the stream as soon as a cap is crossed (`limit_exceeded`); maps blocked addresses to `address_not_allowed` (depends on T020; research R3, R4)
- [X] T022 [P] Create `plugins/git-sync/server/providers/GitHubProvider.ts` implementing the read operations of T021 against `https://api.github.com` and GitHub Enterprise `/api/v3` per research R3 (depends on T021)
- [X] T023 [P] Create `plugins/git-sync/server/providers/GitLabProvider.ts` implementing the read operations of T021 against `/api/v4`, with paginated tree listing and `merge_base` for ancestry per research R3 (depends on T021)
- [X] T024 [P] Create `plugins/git-sync/server/providers/GiteaProvider.ts` implementing the read operations of T021 against `/api/v1`, used for both `gitea` and `other` (depends on T021)
- [X] T025 Create `plugins/git-sync/server/providers/index.ts` exporting `providerForLink(link)` and `providerFor({ provider, repositoryUrl, token })` that choose the class by data-model.md `GitLink.provider` (depends on T022–T024)
- [X] T026 [P] msw tests in `plugins/git-sync/server/providers/GitHubProvider.test.ts`, `GitLabProvider.test.ts` and `GiteaProvider.test.ts`: each read operation's request URL and auth header; 401/403/404/429/5xx/HTML mapped to the fixed codes with no remote body in the error; 3xx not followed and token not sent to the redirect target; response over the per-file cap stops reading; private, loopback and link-local resolved addresses return `address_not_allowed` and the target receives no request (FR-008, FR-009, FR-023)
- [X] T027 [P] Create `plugins/git-sync/server/utils/OKFParser.ts`: strict UTF-8 decode with `TextDecoder({ fatal: true })`, front matter parsed with `js-yaml` `JSON_SCHEMA`, returning only `title` (string, truncated to `DocumentValidation.maxTitleLength`) and `resource` (string) and ignoring all other keys; detects the OKF bundle listing (`okf_version` without `title`) and `*.outline-conflict.md`; `buildTree(paths)` implementing the parent rules of contracts/git-files.md (`dir/index.md`, `name.md` next to `name/`, generated parent titled with the folder name, siblings ordered by file name); errors use the reasons from data-model.md `GitSyncRun.fileErrors`
- [X] T028 [P] Tests for T027 in `plugins/git-sync/server/utils/OKFParser.test.ts`: title from front matter and fallback to file name; `author`, `collection`, `permissions`, `createdAt` keys ignored; custom YAML tags rejected; invalid YAML → `invalid_front_matter`; invalid UTF-8 → `invalid_utf8`; tree for `runbooks/db/index.md` + `runbooks/db/failover.md`; folder without `index.md` gets a generated parent; bundle `index.md` and conflict copies ignored
- [X] T029 [P] Create `plugins/git-sync/server/utils/GitPaths.ts` with folder scoping helpers (`isInFolder`, `toRelative`, `toRepoPath`) that normalize with `path.posix`, reject `..` segments and leading `/`, and accept only `.md`/`.markdown` per data-model.md `GitSyncedFile.path` and `GitLink.folder`; leave image resolution (US2) and outbound path building (US3) as later additions
- [X] T030 [P] Tests for T029 in `plugins/git-sync/server/utils/GitPaths.test.ts` covering folder `""` (repository root), `docs/`, nested folders and `..` escape attempts
- [X] T031 [P] Create `plugins/git-sync/server/utils/GitSyncOwnerHelper.ts`: `isOwnerEligible(link)` (owner exists, not suspended, not deleted, same team, `can(owner, "update", collection)`) and `pausedReasonFor(link)` returning a value of data-model.md `GitLink.pausedReason`; plus `GitSyncLock` wrappers around `MutexLock` on `Redis.ephemeralClient` keyed `gitSync:link:<id>` with extension while held (research R6, R9)
- [X] T032 [P] Tests for T031 in `plugins/git-sync/server/utils/GitSyncOwnerHelper.test.ts`: active manager eligible; suspended, deleted, other-team and read-only owners ineligible with the right reason; `ownerId` null treated as paused
- [X] T033 [P] Create `plugins/git-sync/server/presenters/gitLink.ts` (`presentGitLink`, `presentGitSyncBadge`) and `plugins/git-sync/server/presenters/gitSyncRun.ts` (`presentGitSyncRun`) returning exactly the contracts/api.md `GitLinkResponse`, `GitSyncBadge` and `GitSyncRunResponse` shapes; never read data-model.md `GitLink.token` or `GitLink.webhookSecret`; `presentGitSyncRun` derives `durationMs` and `commitUrl`
- [X] T034 Create `plugins/git-sync/server/api/schema.ts` with zod schemas and inferred types for every endpoint in contracts/api.md (`GitSyncTestSchema`, `GitSyncCreateSchema`, `GitSyncInfoSchema`, `GitSyncUpdateSchema`, `GitSyncIdSchema`, `GitSyncRunsSchema`, `GitSyncDocumentSchema`); enum fields use the values of data-model.md `GitLink.provider` and `GitLink.direction`; `folder` defaults to `docs/` and `direction` to `two_way` per data-model.md `GitLink.folder` and `GitLink.direction`; `includeEditorEmails` defaults per data-model.md `GitLink.includeEditorEmails`; `branch` validated per data-model.md `GitLink.branch`
- [X] T035 Create an empty `gitSync` router in `plugins/git-sync/server/api/gitSync.ts` with `feature(TeamPreference.GitSync)` applied, and register it from `plugins/git-sync/server/index.ts` (depends on T004, T034)

**Checkpoint**: `yarn test server/models/GitLink.test.ts plugins/git-sync/server/utils plugins/git-sync/server/providers` passes and `yarn db:migrate` runs. User story work can begin.

---

## Phase 3: User Story 1 - Link a collection and import it from Git (Priority: P1) 🎯 MVP

**Goal**: A collection manager can test, save and view a link; the first full import of the folder at the branch head runs as the first sync run and creates nested documents; readers see the badge.

**Independent Test**: Link an empty collection to a repository folder with nested Markdown files (msw-backed provider or a real Gitea) and verify the documents, titles and nesting appear, the badge shows the imported commit, and the queued `initial` run becomes `succeeded`.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail.

- [X] T036 [P] [US1] Route tests in `plugins/git-sync/server/api/gitSync.test.ts` for `gitSync.test`, `gitSync.create` and `gitSync.info`: success; bad token returns `ok: false` with `401 unauthorized` and no remote body; HTML page returns `not_a_git_api`; blocked private/loopback/link-local address returns `address_not_allowed` with the administrator message; embedded-credential URL with empty `token` saves, stores the stripped URL (data-model.md `GitLink.repositoryUrl`) and decrypts the token; `http://` URL → 400; second link → 400 with "edit or unlink" message (data-model.md `GitLink.collectionId`); readers and editors → 403 with no row created; workspace toggle off → 400; API-key auth rejected for mutations; rate limit after 10 calls per minute; `collectionId` given as `urlId` slug stores and returns the canonical UUID; `create` response contains `webhookSecret` and `initialRunId` once and `info` never does
- [X] T037 [P] [US1] Task tests in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts` for the full-reconcile path with a fake provider: `runbooks/db/index.md` + `runbooks/db/failover.md` create *db* with *Failover* nested and titled from front matter; generated folder parent; run status `queued → running → succeeded` with `filesChanged`; data-model.md `GitLink.lastSyncedSha` and `GitLink.lastSyncedAt` set only after success; file over `GIT_SYNC_MAX_FILE_BYTES` or more than `GIT_SYNC_MAX_FILES_PER_RUN` files → `failed (limit_exceeded)`, nothing created, cursor unchanged; invalid YAML file skipped and listed in data-model.md `GitSyncRun.fileErrors` while the others are created; toggle off → `skipped (disabled)`; link deleted before the task runs → exits without writes
- [X] T038 [P] [US1] Presenter test in `server/presenters/collection.test.ts`: a linked collection includes `gitSync` with only the contracts/api.md `GitSyncBadge` fields and no token, secret, webhook URL or error; unlinked or toggle-off collections return `gitSync: null`

### Implementation for User Story 1

- [X] T039 [US1] Implement `gitSync.test` in `plugins/git-sync/server/api/gitSync.ts`: `auth()` APP only, `rateLimiter(RateLimiterStrategy.TenPerMinute)`, load collection by id or slug and use `collection.id` afterwards, `authorize(user, "manageGitSync", collection)`, parse the URL with `RepositoryUrl.parse`, resolve the token (field, embedded, or the existing link's stored token only when the origin equals data-model.md `GitLink.tokenOrigin`), call `getRepository` and `getBranch`, return `{ ok, defaultBranch, branchExists, canWrite }` or `{ ok: false, error }` from `GitSyncError.toJSON()` (FR-008, FR-009, FR-012)
- [X] T040 [US1] Implement `gitSync.create` in `plugins/git-sync/server/api/gitSync.ts` under the `transaction()` middleware: reject an existing link (data-model.md `GitLink.collectionId`), require a token, re-run the connection test server-side, check collection is active, not personal, same team and data-model.md `TeamPreference.GitSync` is on; create the `GitLink` with data-model.md `GitLink.ownerId` and `GitLink.createdById` set to the caller, `GitLink.tokenOrigin` from the parsed URL and a 32-byte hex `GitLink.webhookSecret`; create the `queued` `GitSyncRun` (`trigger: "initial"`) in the same transaction; emit `gitLinks.create` with the data-model.md "Events" fields (credential-free URL); schedule `GitSyncInboundTask` from `afterCommit` with non-fatal scheduling; return `presentGitLink` plus `webhookSecret` and `initialRunId` (FR-004 – FR-007, FR-011)
- [X] T041 [US1] Implement `gitSync.info` in `plugins/git-sync/server/api/gitSync.ts`: APP and API auth, resolve the collection by id or slug, `authorize(user, "manageGitSync", collection)`, return `presentGitLink(link)` or `null` with policies (contracts/api.md `gitSync.info`)
- [X] T042 [US1] Create `plugins/git-sync/server/tasks/GitSyncInboundTask.ts` (`BaseTask`) with the run skeleton and the full-reconcile path: reload link, collection and team and exit if any is missing; take the `GitSyncLock` (retryable error if held); mark the run `running`; skip as `disabled` when data-model.md `TeamPreference.GitSync` is off or the collection is archived, and as `paused` when `GitSyncOwnerHelper.isOwnerEligible` fails (set data-model.md `GitLink.pausedAt`/`GitLink.pausedReason`); resolve the branch head; list the folder tree and read every `.md` file through the provider with the run byte budget, validating all files before the first write; build the tree with `OKFParser`; create documents with `documentCreator` (published into the linked collection with `parentDocumentId` from the tree) and record a `GitSyncedFile` per file with data-model.md `GitSyncedFile.path`, `GitSyncedFile.blobSha` and `GitSyncedFile.lastSyncedAt`; one transaction per file; on success set data-model.md `GitLink.lastSyncedSha`, `GitLink.lastSyncedAt`, clear `GitLink.lastError`, finish the run with data-model.md `GitSyncRun.filesChanged`, `GitSyncRun.fileErrors`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`; on failure set data-model.md `GitSyncRun.error` and `GitLink.lastError` (assigning new objects) without moving the cursor; Bull `attempts: 5` with exponential backoff from 30 s for retryable errors; emit `gitLinks.sync`; log errors with link id, provider and operation, no credentials (FR-011, FR-023, FR-024, FR-026, FR-042; research R6, R7)
- [X] T043 [US1] Register `GitSyncInboundTask` and the `gitSync` router in `plugins/git-sync/server/index.ts`
- [X] T044 [US1] Add the `gitSync: GitSyncBadge | null` field to `presentCollection` in `server/presenters/collection.ts`, loading the link (include or a scoped lookup) only when the plugin is enabled and data-model.md `TeamPreference.GitSync` is on, and returning only the badge fields (FR-013, research R11)
- [X] T045 [P] [US1] Add `gitSync?: GitSyncBadge | null` to `app/models/Collection.ts` and expose a `gitSyncBadge` computed for narrow reads
- [X] T046 [P] [US1] Create client models `app/models/GitLink.ts` and `app/models/GitSyncRun.ts` mirroring contracts/api.md `GitLinkResponse` and `GitSyncRunResponse`
- [X] T047 [US1] Create `app/stores/GitLinksStore.ts` with `fetchForCollection(collectionId)` (using `KeyedCoalescedFetch`), `test(params)`, `create(params)` (returns the one-time `webhookSecret` without storing it in the model) and register it in `app/stores/RootStore.ts` (depends on T046)
- [X] T048 [P] [US1] Create `app/components/Collection/GitSync/GitLinkForm.tsx`: provider select, repository URL, token (password input, optional when the URL embeds credentials), branch, folder (default `docs/`), direction, "Include editor email addresses" toggle, **Test connection** with inline success or the credential-free error message per `GitSyncErrorCode` (including the `address_not_allowed` administrator message), and **Save**; `handle*` handlers, labelled inputs, US English full-sentence strings
- [X] T049 [P] [US1] Create `app/components/Collection/GitSync/GitWebhookDetails.tsx` showing the webhook URL and the one-time webhook secret with copy buttons and a note that the secret will not be shown again, including the `Authorization: Bearer <secret>` instruction for *Other Git server*
- [X] T050 [US1] Create `app/components/Collection/GitSync/GitSyncDialog.tsx` that loads the link via `GitLinksStore`, shows `GitLinkForm` when there is no link, `GitWebhookDetails` right after save, and a minimal summary (repository, branch, last run status) otherwise (depends on T047–T049)
- [X] T051 [US1] Add a "Git sync…" action to `app/actions/definitions/collections.tsx`, visible only when the collection policy has `manageGitSync`, opening `GitSyncDialog`, and add it to the collection menu
- [X] T052 [P] [US1] Create `app/scenes/Collection/components/GitSyncBadge.tsx` ("Synced with Git" with credential-free repository URL, branch, short last synced SHA linking to `commitUrl`, relative time, *Open in Git* link to `openUrl`, paused state) reading only `collection.gitSyncBadge`, and render it from `app/scenes/Collection/components/CollectionMeta.tsx`
- [X] T053 [P] [US1] Create the workspace toggle page `plugins/git-sync/client/Settings.tsx` (admin only, "Git sync" switch saving `preferences.gitSync` through the existing team update) plus `plugins/git-sync/client/Icon.tsx` and `plugins/git-sync/client/index.tsx` registering it with `Hook.Settings` in the "Workspace" group (FR-001, research R2)

**Checkpoint**: User Story 1 is fully functional: link, test, save, first import, badge. MVP can be demoed.

---

## Phase 4: User Story 2 - Pushes to the branch update Outline (Priority: P1)

**Goal**: Verified webhook pushes to the linked branch apply added, modified, renamed and removed files to the collection as the link owner, with images, in order, without loops.

**Independent Test**: With a linked collection, deliver signed webhooks for a commit that adds, modifies, renames and removes files in the folder and verify the documents are created, updated in place (open editors update), moved (same id) and archived, and that unsigned, wrong-branch and fork-commit requests change nothing.

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Tests in `plugins/git-sync/server/utils/WebhookVerifier.test.ts`: valid GitHub `X-Hub-Signature-256`, Gitea `X-Gitea-Signature`, GitLab `X-Gitlab-Token` and *Other* `Authorization: Bearer`; missing, wrong and other-provider headers rejected (a GitHub link with only `X-Gitlab-Token` is rejected); comparisons are constant-time via `safeEqual`
- [X] T055 [P] [US2] Route tests in `plugins/git-sync/server/api/webhook.test.ts` covering every row of contracts/webhook.md "Processing order": body over limit → 413; non-UUID id or rate limit exceeded → 401/429; unknown link, archived or deleted collection, toggle off → 401 with the same body as a bad signature; bad signature → 401 and no task queued; non-push event and other branch → 202 and nothing queued; non-hex or all-zero `after` → 202 and nothing queued; valid push → 202 and one task with `jobId = gitSync:inbound:<linkId>:<after>`; paused link still queues
- [X] T056 [P] [US2] Extend `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts` with the diff path: modify updates in place and the collaborative state is replaced (decode `state` to verify, trailing paragraph present); rename with `resource` keeps document id, stars, comments and moves it; rename without `resource` matched by previous path; `resource` pointing to another collection or missing → untouched, new document created, `foreign_resource` reported; duplicate `resource` → first by path wins, `duplicate_resource` reported; removal → archived, not deleted; remove-and-re-add in one push → final state wins; `after` not reachable from head → `failed (commit_not_on_branch)`, nothing changed; generic link with `before` not an ancestor → same; `after` at or behind the cursor → `skipped (already_synced)`; force push → full reconcile archiving files no longer present; two runs delivered out of order → final content equals later push and cursor equals later `after`; own-commit file with matching data-model.md `GitSyncedFile.blobSha` → no revision, `filesChanged: 0`
- [X] T057 [P] [US2] Extend `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts` with authorship and images: commit author email equal to another member's email → revision `userId` is the owner, data-model.md `Revision.sourceMetadata` `git` holds name and email truncated to 255, no notification, activity or event attributed to that member, events carry `data.source = "git"`; relative image imported from the same commit; `../../.env` and non-image paths left unchanged and reported (`image_outside_folder`, `unsupported_image`); absolute `https://` image copied as attachment; blocked or non-absolute URL left unchanged; this workspace's signed attachment URL stored as a stable redirect without download; image bytes count against `GIT_SYNC_MAX_RUN_BYTES`
- [X] T058 [P] [US2] Extend `plugins/git-sync/server/utils/GitPaths.test.ts` for image resolution: `images/x.png`, `./x.png`, `../shared/x.png` inside the folder resolve; anything leaving the folder, absolute paths and `data:` URLs return no repository path

### Implementation for User Story 2

- [X] T059 [P] [US2] Create `plugins/git-sync/server/utils/WebhookVerifier.ts` with `verify(provider, secret, headers, rawBody)` choosing the check only from data-model.md `GitLink.provider` (HMAC-SHA256 for `github` and `gitea`, token equality for `gitlab`, `Authorization: Bearer` for `other`) and `parsePush(provider, headers, body)` returning `{ ref, before, after, authorName? }` or `null` for non-push events per contracts/webhook.md "Push detection"
- [X] T060 [US2] Create `plugins/git-sync/server/api/webhook.ts` implementing `POST gitSync.webhook` in the exact step order of contracts/webhook.md: raw-body byte limit, UUID check, `RateLimiter` on `Redis.ephemeralClient` keyed `gitSync:webhook:<id>`, link/collection/team/toggle checks with an indistinguishable 401, `WebhookVerifier.verify` against the decrypted data-model.md `GitLink.webhookSecret`, push and branch filter against data-model.md `GitLink.branch`, SHA validation, then schedule `GitSyncInboundTask { linkId, before, after, trigger: "webhook" }` with the dedupe `jobId` and a `queued` `GitSyncRun`; respond 202; register it in `plugins/git-sync/server/index.ts` (depends on T059; FR-016 – FR-018, FR-022)
- [X] T061 [US2] Add branch verification to `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`: before any read of file content, `compare(after, branchHead)` must be `identical` or `behind`, and for `other` links `before` must be an ancestor of `after` unless all zeros; otherwise fail with `commit_not_on_branch` and keep the cursor; skip with `already_synced` when `after` is at or behind data-model.md `GitLink.lastSyncedSha` (FR-019; research R6)
- [X] T062 [US2] Add the diff path to `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`: `compare(lastSyncedSha, after)` restricted to the folder (added, modified, renamed, removed), falling back to full reconcile when there is no cursor or the cursor is not an ancestor; enforce `GIT_SYNC_MAX_FILES_PER_RUN` before reading; read and validate every file before the first write (FR-020, FR-023)
- [X] T063 [US2] Implement matching and writes in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`: `resource` matching only when the URL's origin is the workspace URL, its path is `/doc/<slug>` and the loaded document's `collectionId` is the linked collection (then use the loaded `document.id`); else data-model.md `GitSyncedFile.path` (current or previous path); else create; duplicates and foreign resources reported per data-model.md `GitSyncRun.fileErrors`; updates through `documentUpdater` in replace mode (so `withTrailingNode` and `DocumentHelper.applyToState` run under the `NO_KEY_UPDATE` row lock and open editors update); moves through `documentMover`; removals archived one by one with `archiveWithCtx`; skip files whose blob SHA equals data-model.md `GitSyncedFile.blobSha` (own commits, FR-036); clear data-model.md `GitSyncedFile.conflictPath` and `GitSyncedFile.conflictAt` when a newer version of the original file is applied; update the mapping's `GitSyncedFile.path`, `GitSyncedFile.blobSha` and `GitSyncedFile.lastSyncedAt` (FR-025 – FR-028; research R7)
- [X] T064 [US2] Implement authorship in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`: context user is the link owner (data-model.md `GitLink.ownerId`); after each content change create a `Revision` with data-model.md `Revision.sourceMetadata` `git` (`linkId`, `sha`, `authorName`, `authorEmail` truncated to 255 and stored as plain text); all document events carry `data.source = "git"`; no other member set as actor or collaborator (FR-029)
- [X] T065 [US2] Add image resolution to `plugins/git-sync/server/utils/GitPaths.ts` (`resolveImageRef(fileRepoPath, ref, folder)` returning a repository path only when inside the folder and a type in `AttachmentValidation.imageContentTypes`) (FR-030)
- [X] T066 [US2] Create `plugins/git-sync/server/utils/GitSyncImages.ts` that rewrites image references in converted Markdown: relative paths resolved by T065 are read at the same commit through the provider (counting against the run byte budget, capped at `FILE_STORAGE_UPLOAD_MAX_SIZE`) and stored with `attachmentCreator` as the owner; absolute references copied only when `new URL(ref)` has `http:`/`https:` and a hostname, through `Attachment` + `UploadAttachmentFromUrlTask` with `imagesOnly` and `maxUploadSize`; this instance's signed URLs converted with `signedUrlToAttachmentUrl`; never uses `isExternalUrl` as proof; failures reported per data-model.md `GitSyncRun.fileErrors`; call it from `GitSyncInboundTask.ts` before conversion with `DocumentConverter` (FR-030 – FR-032)
- [X] T067 [P] [US2] Return `sourceMetadata.git` from `server/presenters/revision.ts` and add the "via Git" label with the commit author name and email marked unverified to `app/components/DocumentMeta.tsx` and the revision history item that renders revision authorship, reading data-model.md `Revision.sourceMetadata`

**Checkpoint**: User Stories 1 and 2 work: linked collections follow the branch.

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: In a *Two-way* link, publishing, editing or moving a published document commits its OKF file about 60 seconds after the last change, with safe identity and conflict copies; *From Git only* documents show a notice.

**Independent Test**: In a *Two-way* linked collection (fake provider), publish, edit several times within a minute, and move a document; verify exactly one commit per document after the debounce with `resource` in front matter, correct paths and identity, and a conflict copy when Git changed the file.

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] msw tests for `commitFiles` in `plugins/git-sync/server/providers/GitHubProvider.test.ts`, `GitLabProvider.test.ts` and `GiteaProvider.test.ts`: request shapes per research R3, compare-and-swap failure mapped to `conflict`, author and committer fields sent as given
- [X] T069 [P] [US3] Tests in `plugins/git-sync/server/processors/GitSyncDocumentProcessor.test.ts`: `documents.publish`, `documents.update`, `documents.title_change`, `documents.move` in a *Two-way* linked collection schedule one delayed outbound task; drafts, templates, other collections, *From Git only* links and events with `data.source = "git"` schedule nothing
- [X] T070 [P] [US3] Tests in `plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts`: several edits within 60 s → one commit with final content; new document commit includes `resource` and path from `GitPaths`; move commits delete-old/add-new in one commit; head blob SHA differs from data-model.md `GitSyncedFile.blobSha` → `<name>.outline-conflict.md` committed, original untouched, data-model.md `GitSyncedFile.conflictPath` and `GitSyncedFile.conflictAt` set; author name = editor, author email `<userId>@users.noreply.<host>` unless data-model.md `GitLink.includeEditorEmails`, committer Outline; `generated.by` never contains the editor email unless enabled; token without write access → run `failed`, `lastError` set, inbound unaffected; paused or unlinked link → no commit; new blob SHA stored in the mapping
- [X] T071 [P] [US3] Tests for outbound paths in `plugins/git-sync/server/utils/GitPaths.test.ts`: mapped path kept on title change; top-level, `<dir>/index.md` parent, `<name>.md` parent; reserved and taken names get ` (n)` suffixes; move keeps base name
- [X] T072 [P] [US3] Route tests for `gitSync.documentInfo` and `gitSync.dismissConflict` in `plugins/git-sync/server/api/gitSync.test.ts`: readers get `linked` and `direction` with `path`/`conflict` null; editors get `path` and `conflict`; unlinked collection → `{ linked: false }`; dismiss requires `manageGitSync`; slug `documentId` resolved to the canonical id

### Implementation for User Story 3

- [X] T073 [US3] Add `commitFiles({ branch, parentSha, files: [{ path, content | delete, expectedBlobSha }], message, author, committer })` to the `GitProvider` interface in `plugins/git-sync/server/providers/BaseGitProvider.ts` and implement it in `GitHubProvider.ts` (blobs → tree → commit → fast-forward-only `PATCH refs/heads`), `GitLabProvider.ts` (`POST /repository/commits` with `last_commit_id`) and `GiteaProvider.ts` (`POST /contents` ChangeFiles with per-file `sha`) in `plugins/git-sync/server/providers/` (research R3, R8)
- [X] T074 [P] [US3] Add a `generatedBy` option to `OKFHelper.frontmatter` in `server/models/helpers/OKFHelper.ts` so callers can write `human:<display name>` instead of the editor email; keep existing export behavior unchanged and cover both in the existing OKFHelper tests
- [X] T075 [US3] Add outbound path building to `plugins/git-sync/server/utils/GitPaths.ts` (`pathForDocument(document, mappings)`) per contracts/git-files.md "Outbound paths", using `serializeFilename` and the collision suffix rule from `ExportDocumentTreeTask`, producing values valid for data-model.md `GitSyncedFile.path`
- [X] T076 [US3] Create `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts`: reload link and document and exit if missing, not published, not in the linked collection, data-model.md `GitLink.direction` is `from_git`, toggle off or link paused (record `skipped` with the matching data-model.md `GitSyncRun.skipReason`); exit if `document.updatedAt` is later than the scheduled event's `createdAt` (debounce); take the `GitSyncLock`; build content with `DocumentHelper.toMarkdown` and `OKFHelper.frontmatter` (`resource` always, `generatedBy` per data-model.md `GitLink.includeEditorEmails`); read the head blob SHA and commit the file, or the `.outline-conflict.md` copy when it differs from data-model.md `GitSyncedFile.blobSha`; retry once on CAS failure then treat as conflict; author/committer/message per contracts/git-files.md "Commits Outline makes"; create or update the `GitSyncedFile` (data-model.md `GitSyncedFile.path`, `GitSyncedFile.blobSha`, `GitSyncedFile.lastSyncedAt`, `GitSyncedFile.conflictPath`, `GitSyncedFile.conflictAt`); record a `GitSyncRun` with `direction: "outbound"`, `trigger: "edit"`, data-model.md `GitSyncRun.documentId` and `GitSyncRun.commitSha`; on failure set data-model.md `GitLink.lastError` without affecting inbound; emit `gitLinks.sync` (FR-033 – FR-035)
- [X] T077 [US3] Create `plugins/git-sync/server/processors/GitSyncDocumentProcessor.ts` (`BaseProcessor`) handling `documents.publish`, `documents.update`, `documents.title_change` and `documents.move`, ignoring `data.source = "git"`, drafts, templates and collections without a *Two-way* link, and scheduling `GitSyncOutboundTask` with a 60 s delay and the event `createdAt`; register the processor and task in `plugins/git-sync/server/index.ts` (research R8)
- [X] T078 [US3] Implement `gitSync.documentInfo` and `gitSync.dismissConflict` in `plugins/git-sync/server/api/gitSync.ts` per contracts/api.md, resolving `documentId` slugs to `document.id`, returning `path`/`conflict` only when `can(user, "update", document)`, and clearing data-model.md `GitSyncedFile.conflictPath` and `GitSyncedFile.conflictAt` on dismiss (APP auth only, manager only)
- [X] T079 [US3] Add `fetchDocumentInfo(documentId)` and `dismissConflict(documentId)` to `app/stores/GitLinksStore.ts`
- [X] T080 [US3] Create `app/scenes/Document/components/GitSyncNotice.tsx` showing, for linked documents, the *From Git only* notice ("Edits made in Outline are not sent to Git. They are replaced the next time this file changes in Git.") and, for people who can edit, the conflict notice with the conflict file path and a dismiss button for managers; render it from `app/scenes/Document/components/Notices.tsx`

**Checkpoint**: Two-way sync works; US1 and US2 still pass.

---

## Phase 6: User Story 4 - See sync status (Priority: P2)

**Goal**: Everyone who can read the collection, and public share visitors, see the badge with live updates; managers see the sync panel with owner, runs, webhook URL and last error.

**Independent Test**: View a linked collection as a manager, a reader and a public share visitor; compare responses of `collections.info`, `shares.info`, `gitSync.info` and `gitSync.runs` and the rendered UI.

### Tests for User Story 4 ⚠️

- [X] T081 [P] [US4] Route tests in `plugins/git-sync/server/api/gitSync.test.ts` for `gitSync.runs`: managers get paginated runs (max 25) newest first with `durationMs`, `commitUrl`, data-model.md `GitSyncRun.fileErrors` and `GitSyncRun.error`; readers and editors get 403 for `runs` and `info`
- [X] T082 [P] [US4] Tests in `server/routes/api/shares/shares.test.ts` (existing file) that a public share of a linked collection returns `gitSync` with only badge fields and nothing about the webhook, owner, runs or errors
- [X] T083 [P] [US4] Test in `server/queues/processors/WebsocketsProcessor.test.ts` (create collocated if absent) that `gitLinks.sync` sends only the badge fields to the collection channel

### Implementation for User Story 4

- [X] T084 [US4] Implement `gitSync.runs` in `plugins/git-sync/server/api/gitSync.ts` (APP and API auth, `authorize(user, "read", link)`, standard pagination with max 25, ordered by `createdAt DESC`, `presentGitSyncRun`)
- [X] T085 [US4] Ensure `shares.info` passes `isPublic` through to `presentCollection` so the badge appears on public shares, in `server/routes/api/shares/shares.ts` and `server/presenters/share.ts` if needed (FR-013, FR-015)
- [X] T086 [US4] Handle `gitLinks.sync` in `server/queues/processors/WebsocketsProcessor.ts` by sending the collection with the refreshed badge (badge fields only) to the collection's channel (research R11)
- [X] T087 [US4] Add `fetchRuns(linkId)` to `app/stores/GitLinksStore.ts`
- [X] T088 [US4] Create `app/components/Collection/GitSync/GitSyncPanel.tsx` for managers showing the owner, recent runs (commit, files changed, duration, result, skip reason, file errors), the webhook URL with copy, the paused state and the last error (operation, status code and localized message from `GitSyncErrorCode`); switch `GitSyncDialog.tsx` to render the panel when a link exists (FR-014)
- [X] T089 [P] [US4] Render `GitSyncBadge` on public shares from the shared collection scene under `app/scenes/Shared/` and make sure the badge exposes only the link to the repository and commit; verify it uses `useComputed`/narrow reads so collection page re-renders are limited (FR-013)

**Checkpoint**: Status is visible to the right audiences; US1–US3 unaffected.

---

## Phase 7: User Story 5 - Manage, take over and unlink (Priority: P3)

**Goal**: Managers can change settings, rotate credentials, take over and unlink; links pause automatically when the owner becomes ineligible; deleting a collection deletes its link; admins can find links for offboarding.

**Independent Test**: Suspend the link owner and verify the link pauses and pushes do nothing, then take over as another manager and verify syncing resumes from the last synced commit; change the host without a token and verify rejection; unlink and verify webhooks return 401 and documents remain.

### Tests for User Story 5 ⚠️

- [X] T090 [P] [US5] Route tests in `plugins/git-sync/server/api/gitSync.test.ts` for `update`, `rotateSecret`, `takeOver` and `delete`: branch/folder/direction change takes effect and resets data-model.md `GitLink.lastSyncedSha`; mappings outside a new folder removed, documents kept; host change without token → 400, nothing saved, msw asserts the old token never reached the new host (data-model.md `GitLink.tokenOrigin`); host change with new token saves; rotate returns a new secret once and the old secret no longer verifies; take over sets data-model.md `GitLink.ownerId` to the caller, clears `GitLink.pausedAt`/`GitLink.pausedReason` and queues a `take_over` run; delete removes the row, runs and mappings, keeps documents, and the webhook then returns 401; every mutation is 403 for readers and editors and rejected for API keys; events emitted with field names only
- [X] T091 [P] [US5] Tests in `plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts`: `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, membership permission downgrade, `collections.remove_group`, `groups.remove_user` and `groups.delete` pause affected links with the right data-model.md `GitLink.pausedReason`; unaffected links untouched; queued inbound run after suspension is `skipped (paused)` with the cursor unchanged
- [X] T092 [P] [US5] Tests in `plugins/git-sync/server/processors/GitSyncCollectionProcessor.test.ts` (deleting a collection deletes its link) and `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.test.ts` (keeps the newest 100 runs per link and removes runs older than 30 days)

### Implementation for User Story 5

- [X] T093 [US5] Implement `gitSync.update` in `plugins/git-sync/server/api/gitSync.ts`: APP auth, `TenPerMinute`, `authorize(user, "update", link)`, reload the link with `LOCK.NO_KEY_UPDATE` in the transaction; if the new URL's origin differs from data-model.md `GitLink.tokenOrigin`, require a new token in the request and otherwise fail with "A new access token is required for a different server."; re-run the connection test when provider or URL changes; reset data-model.md `GitLink.lastSyncedSha` on branch or folder change and delete `GitSyncedFile` rows outside the new folder; validate data-model.md `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`; emit `gitLinks.update` with field names only (FR-010, story 5 scenarios 1–2)
- [X] T094 [US5] Implement `gitSync.rotateSecret`, `gitSync.takeOver` and `gitSync.delete` in `plugins/git-sync/server/api/gitSync.ts`: rotate replaces data-model.md `GitLink.webhookSecret` and returns it once; take over sets data-model.md `GitLink.ownerId`, clears `GitLink.pausedAt` and `GitLink.pausedReason`, emits `gitLinks.take_over` and schedules a `take_over` inbound run from `afterCommit` with non-fatal scheduling; delete emits `gitLinks.delete` (credential-free URL) and hard-deletes the row (FR-038, FR-039)
- [X] T095 [US5] Make `GitSyncInboundTask.ts` handle `trigger: "take_over"` by syncing from data-model.md `GitLink.lastSyncedSha` to the branch head, in `plugins/git-sync/server/tasks/GitSyncInboundTask.ts`
- [X] T096 [P] [US5] Create `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts` that re-evaluates links for the events listed in research R9 with `GitSyncOwnerHelper` and sets data-model.md `GitLink.pausedAt` and `GitLink.pausedReason` (clearing them when the owner becomes eligible again), emitting `gitLinks.update` so the badge refreshes (FR-037, SC-007)
- [X] T097 [P] [US5] Create `plugins/git-sync/server/processors/GitSyncCollectionProcessor.ts` deleting the link on `collections.delete` with a `gitLinks.delete` event (FR-040)
- [X] T098 [P] [US5] Create `plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts` as a daily cron task applying the retention rule from data-model.md `GitSyncRun` "Retention"
- [X] T099 [US5] Register `GitSyncOwnerProcessor`, `GitSyncCollectionProcessor` and `CleanupGitSyncRunsTask` in `plugins/git-sync/server/index.ts`
- [X] T100 [US5] Add `update`, `rotateSecret`, `takeOver` and `delete` to `app/stores/GitLinksStore.ts`
- [X] T101 [US5] Extend `app/components/Collection/GitSync/GitSyncPanel.tsx` with **Edit** (reusing `GitLinkForm` in edit mode, token field required when the host changes), **Rotate webhook secret** (shows `GitWebhookDetails` once), **Take over** prompt when paused, and **Unlink** with a confirmation explaining documents stay in the collection
- [X] T102 [US5] Add a server endpoint `gitSync.list` (admin only, workspace-wide, returns collection, owner and paused state without credentials) to `plugins/git-sync/server/api/gitSync.ts` and show the list of linked collections on `plugins/git-sync/client/Settings.tsx` so admins can find links to reassign during offboarding (research R2)

**Checkpoint**: All user stories are independently functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Hardening across stories (plan phase 8)

- [X] T103 [P] Secret-leak tests in `plugins/git-sync/server/presenters/gitLink.test.ts`: `presentGitLink`, `presentGitSyncBadge`, `presentGitSyncRun` and every `gitLinks.*` event `data` never contain data-model.md `GitLink.token`, `GitLink.webhookSecret` or URL credentials (SC-006, FR-006)
- [X] T104 [P] Logging test in `plugins/git-sync/server/utils/GitSyncError.test.ts`: errors logged and reported through `Logger` pass through the existing sanitization with link id, provider and operation, and contain no token, secret, query string or URL credentials (FR-042)
- [X] T105 [P] Concurrency test in `plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts`: an Outline edit racing an inbound run for the same file applies the Git change to the current state, then the debounced outbound run creates a conflict copy rather than overwriting (spec edge case)
- [X] T106 [P] Add JSDoc to every exported function and class in `plugins/git-sync/server/` and the new `server/models/Git*.ts`, `server/policies/gitLink.ts` and `shared/types/gitSync.ts`
- [X] T107 Run `yarn tsc`, `yarn lint` and `yarn format` and fix all issues in `plugins/git-sync/`, `server/`, `shared/` and `app/`
- [X] T108 Run the automated suites listed in `specs/001-git-backed-collections/quickstart.md` and the manual walkthrough (via the `verify-outline` skill), and confirm the database spot checks return the expected results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational and on `GitSyncInboundTask` from US1 (T042), which it extends with the diff path.
- **US3 (Phase 5)**: Depends on Foundational. Needs a link to exist, so for testing uses `buildGitLink`; independent of US2 except that T063's own-commit skip reads the blob SHA US3 writes (each is testable alone).
- **US4 (Phase 6)**: Depends on Foundational and on the presenters and `GitSyncDialog` from US1 (T033, T044, T050).
- **US5 (Phase 7)**: Depends on Foundational and on `gitSync.ts`, `GitSyncPanel` (US4 T088) and `GitSyncInboundTask` (US1 T042).
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1, MVP) ─┬─► US2 (P1)
                      │                  ├─► US4 (P2) ─► US5 (P3)
                      └─► US3 (P2)       └───────────────► US5 (P3)
```

### Within Each User Story

- Tests first; they must fail before the implementation.
- Server models/utilities → tasks/processors → API routes → client store → UI.
- Tasks touching the same file (`gitSync.ts`, `GitSyncInboundTask.ts`, `GitLinksStore.ts`, `GitPaths.ts`) are sequential.

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: T007–T009, T011–T014, T017–T020, T027–T033 in parallel; T022–T024 in parallel after T021; T026 after T022–T025.
- US1: T036–T038 in parallel; T045, T046, T048, T049, T052, T053 in parallel with the server work.
- US2: T054–T058 in parallel; T059 and T067 in parallel with T061–T066.
- US3: T068–T072 in parallel; T074 in parallel with T073 and T075.
- US4: T081–T083 in parallel; T089 in parallel with T084–T088.
- US5: T090–T092 in parallel; T096–T098 in parallel.
- After Foundational, US1 and US3 can be built by different people at the same time.

---

## Parallel Example: User Story 1

```bash
# Tests first:
Task: "Route tests for gitSync.test/create/info in plugins/git-sync/server/api/gitSync.test.ts"
Task: "Full-reconcile tests in plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts"
Task: "Badge presenter test in server/presenters/collection.test.ts"

# Client work alongside the server routes:
Task: "Client models in app/models/GitLink.ts and app/models/GitSyncRun.ts"
Task: "GitLinkForm in app/components/Collection/GitSync/GitLinkForm.tsx"
Task: "GitWebhookDetails in app/components/Collection/GitSync/GitWebhookDetails.tsx"
Task: "GitSyncBadge in app/scenes/Collection/components/GitSyncBadge.tsx"
Task: "Workspace toggle in plugins/git-sync/client/Settings.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "WebhookVerifier tests in plugins/git-sync/server/utils/WebhookVerifier.test.ts"
Task: "Webhook route tests in plugins/git-sync/server/api/webhook.test.ts"
Task: "Image path tests in plugins/git-sync/server/utils/GitPaths.test.ts"
Task: "WebhookVerifier in plugins/git-sync/server/utils/WebhookVerifier.ts"
Task: "via Git label in server/presenters/revision.ts and app/components/DocumentMeta.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "commitFiles msw tests in plugins/git-sync/server/providers/*Provider.test.ts"
Task: "Processor tests in plugins/git-sync/server/processors/GitSyncDocumentProcessor.test.ts"
Task: "Outbound task tests in plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts"
Task: "OKFHelper generatedBy option in server/models/helpers/OKFHelper.ts"
```

## Parallel Example: User Story 4

```bash
Task: "gitSync.runs route tests in plugins/git-sync/server/api/gitSync.test.ts"
Task: "Public share badge test in server/routes/api/shares/shares.test.ts"
Task: "Websocket badge test in server/queues/processors/WebsocketsProcessor.test.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Owner processor tests in plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts"
Task: "GitSyncOwnerProcessor in plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts"
Task: "GitSyncCollectionProcessor in plugins/git-sync/server/processors/GitSyncCollectionProcessor.ts"
Task: "CleanupGitSyncRunsTask in plugins/git-sync/server/tasks/CleanupGitSyncRunsTask.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: link a collection, run the first import, check the badge and the US1 tests.
5. Demo behind `GIT_SYNC_ENABLED=true` to design partners.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → one-time import from Git (MVP).
3. US2 → Outline follows the branch (completes the P1 scope; the minimum for the design-partner beta).
4. US3 → two-way sync.
5. US4 → status for readers, share visitors and managers.
6. US5 → ongoing management and offboarding (required before GA because of G5).
7. Polish → security hardening (SC-006) and quickstart validation.

### Parallel Team Strategy

1. Team completes Setup + Foundational together.
2. Then: Developer A takes US1 then US2 (inbound), Developer B takes US3 (outbound), Developer C takes the client work of US1 then US4.
3. US5 follows once US4's panel exists.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- data-model.md is the canonical source for field types, nullability, lengths, enums and validation; tasks cite `Entity.field` instead of restating constraints.
- Do not add translation strings manually; they are extracted automatically.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
