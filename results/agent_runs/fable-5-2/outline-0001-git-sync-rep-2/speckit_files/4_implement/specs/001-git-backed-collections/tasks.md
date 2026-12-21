---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/webhook.md, contracts/files.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but quickstart.md names the test files that must pass and the repository rules in `AGENTS.md` require collocated unit tests for utilities and business logic. Test tasks sit next to the code they cover and do not have to be written first. Server test files that use `vi.mock` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US6)
- Every task names the file it changes

## Path Conventions

Monorepo, as laid out in plan.md "Project Structure":

- `shared/` for types and validation shared by client and server
- `server/` for core models, migration, policies and existing routes
- `plugins/gitsync/server/` for the API, webhook, providers, tasks and processors
- `app/` for the client

Field constraints are defined once in data-model.md and are cited as `Entity.field`. Tasks do not repeat them.

## Decisions made while generating tasks

Nobody was available to answer questions. These were decided here and should be reviewed before `/speckit-implement`:

- **Tests are included** (see above).
- **The first import is built in US1, not US2.** plan.md lists "file application" under US2, but US1's independent test needs imported documents. The inbound task, file parsing, nesting and images are in US1. US2 adds the webhook, change detection between commits, renames and removals.
- **`gitSync.update` is in US1** because US1 scenario 3 covers editing a link and quickstart Scenario 4 needs to change direction. US6 adds take-over, unlink and pausing.
- **The owner check (`ensureActive`) and redaction are foundational**, so no story ships a sync that runs for a suspended owner or logs a secret. US6 adds the pause state, the notification and take-over.
- **Conflict state reaches the client through a new endpoint, `gitSync.conflicts`.** spec.md FR-029 requires a conflict notice on the document, but contracts/api.md defines no field or endpoint that carries it. T076 adds `gitSync.conflicts` (body `{ id }`, readers of the collection, returns `{ documentId, path, conflictPath, conflictedAt }[]`). This is an addition to the contract and needs confirmation.
- **Before US3 is delivered, a *Two-way* link does not yet commit and a *From Git only* link is not yet read-only.** If US1 and US2 are released on their own, do it behind `GIT_SYNC_ENABLED` only.
- The open items already listed in plan.md "Decisions needing human confirmation" still apply.

## Decisions made while implementing

Nobody was available to answer questions. These were decided during `/speckit-implement` and should be reviewed:

- **`GitSync.ownerId` is nullable with `ON DELETE SET NULL`.** A link whose owner row is gone is paused as *owner removed* instead of blocking the deletion of the user.
- **`GIT_SYNC_ENABLED` defaults to false** and is true in `.env.test`. Nothing of the plugin is registered when it is off.
- **Titles** come from front matter `title`, otherwise from the file name (for `index.md`, the directory name), per contracts/files.md. A leading heading in the body is not used as the title.
- **Truncated runs** do not advance `lastSyncedCommit` and are not continued automatically. The next push or *Sync now* continues; files already applied are recognised by their blob id.
- **Manual, take-over and first runs list the folder in full**; webhook runs compare two commits.
- **`GitSyncFile.contentHash`** is the SHA-256 of the title and body Markdown, not of the rendered file.
- **Outbound paths**: a retitle never renames a file, and a document keeps the `index.md` form once it had children.
- **Conflict detection** compares the blob at the branch head with the blob last synced. The Outline version is written to `<name>.outline-conflict.md`; the notice clears when that file is no longer in the repository. A Git change that overwrites an unsynced Outline edit also preserves the Outline version in a conflict copy.
- **A new one-minute cron interval** (`TaskInterval.Minute`) was added for the sweep that picks up pending runs.
- **A collection ability `writeDocument`** was added, so that pins, history and document membership stay available in a *From Git only* collection while content abilities are denied.
- **Member notifications for publishes and revisions are not sent for changes made through Git**; public share subscribers are still notified.
- **The revision presenter returns `createdByName`, `externalId` and `externalUrl`** in `sourceMetadata`, which the history view needs to show the commit author and link.
- **An image reference that leaves the repository** leaves the file applied, keeps the reference as written and is reported on the run as `image_path_not_allowed` (the run is then *partial*).
- **A repeated webhook delivery** creates no second run unless the earlier run for that commit finished without bringing the link to that commit.
- **Gitea**: the comparison endpoint of Gitea 1.22 does not take commit ids, so the provider falls back to the commit listing (`sha` and `not`). Found by running quickstart.md against Gitea 1.22.6.
- **Provider limits**: GitLab cannot set a committer different from the token owner, and on GitLab and Gitea the check of the branch head before a commit is not atomic; each file carries its expected blob as the guard.

## Validation record (T118, T119)

- Automated checks: every test file under `plugins/gitsync/server/`, the extended policy, revision, share and notification suites, `yarn lint` (no errors) and `yarn tsc` pass.
- quickstart.md was walked through over the API against a production build and a local Gitea 1.22.6 behind TLS: Scenario 1 (test connection categories, link, nested import with image, credentials stripped from the URL), Scenario 2 (push, repeated and invalid deliveries, rename keeps the document, removal archives), Scenario 3 (foreign `resource` creates a new document, escaping image paths are not read), Scenario 4 (one commit per document, author and committer, `resource`, moved file, conflict copy and its resolution, *From Git only* returns `403` while comments work), Scenario 5 (public share summary only after opting in; token and secret absent from the log and from the `events`, `git_sync_runs`, `git_syncs`, `revisions` and `documents` tables), Scenario 6 (revision carries the commit author and link), Scenario 7 steps 3 and 4 (URL change without token refused; unlink removes the rows, the webhook URL returns `401`, documents remain), Scenario 8 (workspace switch; private addresses refused as *not permitted* without `ALLOWED_PRIVATE_IP_ADDRESSES`).
- Not run against a live instance: anything in the browser (no browser could be started in this environment, so the dialog, badge, sync panel, read-only notice and live editor update are covered only by type checking and the production build), Scenario 7 steps 1 and 2 (a second signed-in manager was not available; covered by `gitSyncPauser.test.ts` and `GitSyncPausedEmail.test.ts`), GitHub, GitLab and generic Git servers (covered by mocked HTTP tests only), and the timing targets SC-001 and SC-002 beyond observing that an inbound delivery was applied within a few seconds and an edit was committed after the 60 second debounce.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, configuration and the one new dependency

- [X] T001 Create the plugin skeleton: `plugins/gitsync/plugin.json` and an empty registration module `plugins/gitsync/server/index.ts`, following `plugins/webhooks/plugin.json` and `plugins/webhooks/server/index.ts`
- [X] T002 Add `plugins/gitsync/server/env.ts` with `GIT_SYNC_ENABLED` and the four overridable limits from research.md R10 (files per run, Markdown file size, bytes per run, request timeout), make `plugins/gitsync/server/index.ts` register nothing when the plugin is disabled, and document the variables in `.env.sample`
- [X] T003 [P] Add `isomorphic-git` with `yarn add isomorphic-git` (updates `package.json` and `yarn.lock`), per research.md R3

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, schema, models, policy and the security helpers that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types

- [X] T004 [P] Create `shared/types/gitSync.ts` with the nine enums in data-model.md "Enums", with JSDoc, and export them from `shared/types/index.ts`
- [X] T005 [P] Add `AuthenticationType.GIT = "git"` in `shared/types/auth.ts` (data-model.md "Enums")
- [X] T006 [P] Add `TeamPreference.GitSync` in `shared/types/index.ts` with default `true` in `TeamPreferenceDefaults` in `shared/constants.ts`, and make sure `teams.update` accepts it for admins in `server/routes/api/teams/schema.ts` (FR-001, contracts/api.md "Changes to existing responses")
- [X] T007 [P] Add `GitSyncValidation` to `shared/validations.ts` holding the maximum lengths of data-model.md `GitSync.repositoryUrl`, `GitSync.branch`, `GitSync.folder`, `GitSyncFile.path` and the limits of research.md R10 (excerpt length, skipped entries, runs per page)

### Database and models

- [X] T008 Generate the migration with `yarn sequelize migration:create --name=create-git-sync` and write `server/migrations/<timestamp>-create-git-sync.js` creating `git_syncs`, `git_sync_credentials`, `git_sync_runs` and `git_sync_files` with every column, default, foreign key, cascade and index in data-model.md (including the unique indexes behind `GitSync.collectionId`, `GitSync.webhookId`, `GitSyncRun.deliveryKey`, `GitSyncFile.path` and `GitSyncFile.documentId`), plus the nullable `Collection.gitSyncDirection` column on `collections`; all in one transaction with a working `down`
- [X] T009 [P] Create `server/models/GitSync.ts` per data-model.md "GitSync": fields `GitSync.teamId`, `GitSync.collectionId`, `GitSync.ownerId`, `GitSync.provider`, `GitSync.repositoryUrl`, `GitSync.branch`, `GitSync.folder`, `GitSync.direction`, `GitSync.state`, `GitSync.pausedReason`, `GitSync.webhookId`, `GitSync.lastSyncedCommit`, `GitSync.lastSyncedAt`, `GitSync.lastError`, `GitSync.showOnPublicShares`, `GitSync.authorEmailMode`; the validation rules listed under "Validation" as model validators; associations; not paranoid; `@SkipChangeset` on the fields named under "Events"
- [X] T010 [P] Create `server/models/GitSyncCredential.ts` per data-model.md "GitSyncCredential": `GitSyncCredential.gitSyncId`, `GitSyncCredential.accessToken` and `GitSyncCredential.webhookSecret` with `@Encrypted` and `@SkipChangeset`, no default scope that includes it from `GitSync`
- [X] T011 [P] Create `server/models/GitSyncRun.ts` per data-model.md "GitSyncRun": `GitSyncRun.gitSyncId`, `GitSyncRun.teamId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.deliveryKey`, `GitSyncRun.beforeCommit`, `GitSyncRun.afterCommit`, `GitSyncRun.changes`, `GitSyncRun.filesChanged`, `GitSyncRun.truncated`, `GitSyncRun.skipped`, `GitSyncRun.error`, `GitSyncRun.documentId`, `GitSyncRun.actorId`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`; replace JSON attributes instead of mutating them
- [X] T012 [P] Create `server/models/GitSyncFile.ts` per data-model.md "GitSyncFile": `GitSyncFile.gitSyncId`, `GitSyncFile.documentId`, `GitSyncFile.path`, `GitSyncFile.blobSha`, `GitSyncFile.contentHash`, `GitSyncFile.lastCommit`, `GitSyncFile.conflictPath`, `GitSyncFile.conflictedAt`
- [X] T013 Export the four models from `server/models/index.ts` and add the `Collection.gitSyncDirection` column (data-model.md "Changes to existing models") to `server/models/Collection.ts`
- [X] T014 Add the event names `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run` with `GitSyncEvent` and `GitSyncRunEvent` types to `server/types.ts`, and include them wherever audit event names are enumerated so they appear in `events.list` (FR-039, research.md R14)

### Authorisation

- [X] T015 Create `server/policies/gitSync.ts` with `read`, `update`, `delete` and `readSecret` abilities that defer to the collection (`read` for readers, the rest for `can(user, "update", collection)`), and register it in `server/policies/index.ts` (FR-003)
- [X] T016 [P] Confirm that no route or middleware accepts `AuthenticationType.GIT` as a request credential (research.md R9 "Risk"); search usages of `AuthenticationType` under `server/middlewares/authentication.ts` and `server/routes/`, and fix any "all types" list so that `GIT` is excluded

### Outbound request safety and redaction

- [X] T017 [P] Implement `plugins/gitsync/server/helpers/RedactionHelper.ts` (`redact` and `excerpt`) per research.md R14 and the excerpt limit in R10, with `plugins/gitsync/server/helpers/RedactionHelper.test.ts` covering the token, the secret, their base64 and URL-encoded forms, URL userinfo, HTML stripped to plain text, and truncation
- [X] T018 [P] Implement `plugins/gitsync/server/helpers/RepositoryUrlHelper.ts` per research.md R4 (HTTPS only, userinfo moved out and returned as a token candidate, query and fragment removed, web links for *Open in Git* and commits, API origin per provider from R3), enforcing data-model.md `GitSync.repositoryUrl`, with `plugins/gitsync/server/helpers/RepositoryUrlHelper.test.ts` (FR-004, FR-005)
- [X] T019 [P] Implement `plugins/gitsync/server/helpers/GitSyncPathHelper.ts` per research.md R8 "Confinement" and contracts/files.md "Path safety" and "Nesting" (normalise, confine to folder or repository, path to tree mapping), enforcing data-model.md `GitSync.folder` and `GitSyncFile.path`, with `plugins/gitsync/server/helpers/GitSyncPathHelper.test.ts` covering `..` segments, absolute paths, backslashes, NUL and images outside the repository
- [X] T020 Implement `plugins/gitsync/server/providers/GitHttpClient.ts` on `server/utils/fetch.ts` per research.md R2 (default address filtering, never `allowPrivateIPAddress`, manual redirects to the same origin only and at most three, timeout, per-request and per-run byte counters enforced while streaming, errors mapped to `GitSyncErrorCategory` and redacted with `RedactionHelper`), with `plugins/gitsync/server/providers/GitHttpClient.test.ts` covering a blocked private address, a cross-origin redirect that must not receive `Authorization` or `PRIVATE-TOKEN`, an oversized body that stops being read, and a timeout (FR-008, FR-018)
- [X] T021 Define the `GitProvider` interface in `plugins/gitsync/server/providers/GitProvider.ts` with `test`, `head`, `list` (folder at a commit, for first import), `compare`, `readFile` and `commit` (research.md R3 and R6), plus the shared result and error types

### Owner authority and presentation

- [X] T022 Implement `ensureActive` in `plugins/gitsync/server/commands/gitSyncPauser.ts` per research.md R9: reload the owner and return whether the link may sync (owner not suspended or deleted, same team, `can(owner, "update", collection)`, workspace switch on, `GIT_SYNC_ENABLED`, collection active). It only reports here; pausing is added in US6 (FR-001, FR-022)
- [X] T023 [P] Implement `plugins/gitsync/server/presenters/gitSync.ts` as `presentGitSync(link, { isManager })` per contracts/api.md "GitSync" and research.md R15; it takes no credential argument, and reader output omits `webhookUrl`, `lastError`, `showOnPublicShares` and `authorEmailMode`

**Checkpoint**: Foundation ready. `yarn db:migrate`, `yarn tsc` and the three helper tests and `GitHttpClient.test.ts` pass.

---

## Phase 3: User Story 1 - Link a collection and import from Git (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a repository folder, tests the connection, sees the webhook URL and secret, and the folder at the branch head is imported as nested documents with images.

**Independent Test**: quickstart.md Scenario 1 and the workspace switch part of Scenario 8. Link a collection to a folder with nested Markdown files and confirm one document per file with matching titles, nesting and images.

### Provider clients (read side)

Each provider must be checked against the provider's current API documentation while it is written (research.md preamble). Tests use mocked HTTP responses only.

- [X] T024 [P] [US1] Implement `test`, `head`, `list` and `readFile` in `plugins/gitsync/server/providers/GitHubProvider.ts` on `GitHttpClient`, with `plugins/gitsync/server/providers/GitHubProvider.test.ts`
- [X] T025 [P] [US1] Implement `test`, `head`, `list` and `readFile` in `plugins/gitsync/server/providers/GitLabProvider.ts` on `GitHttpClient`, with `plugins/gitsync/server/providers/GitLabProvider.test.ts`
- [X] T026 [P] [US1] Implement `test`, `head`, `list` and `readFile` in `plugins/gitsync/server/providers/GiteaProvider.ts` on `GitHttpClient`, with `plugins/gitsync/server/providers/GiteaProvider.test.ts`
- [X] T027 [P] [US1] Implement `test`, `head`, `list` and `readFile` in `plugins/gitsync/server/providers/GenericGitProvider.ts` using `isomorphic-git` with its HTTP client replaced by `GitHttpClient`, a temporary directory per run that is always removed, and shallow single-branch fetches (research.md R3), with `plugins/gitsync/server/providers/GenericGitProvider.test.ts`
- [X] T028 [US1] Implement the provider factory in `plugins/gitsync/server/providers/index.ts`: builds the provider for a link by loading its `GitSyncCredential` explicitly, or from entered settings for a test; maps categorised failures per FR-007

### Link management API

- [X] T029 [US1] Write the Zod schemas for `gitSync.info`, `gitSync.test`, `gitSync.create` and `gitSync.update` in `plugins/gitsync/server/api/schema.ts` per contracts/api.md, validating against data-model.md `GitSync.provider`, `GitSync.repositoryUrl`, `GitSync.branch`, `GitSync.folder`, `GitSync.direction` and `GitSync.authorEmailMode`
- [X] T030 [US1] Implement `plugins/gitsync/server/commands/gitSyncCreator.ts` per contracts/api.md `gitSync.create`: one transaction that locks, creates the link with the caller as `GitSync.ownerId`, generates `GitSync.webhookId` and `GitSyncCredential.webhookSecret`, stores `GitSyncCredential.accessToken` (from the field or from URL credentials, FR-005), sets `Collection.gitSyncDirection`, inserts an `initial` `GitSyncRun`, emits `gitSync.created` through `createWithCtx`, and schedules the inbound task from `afterCommit` without failing the request if the queue is down
- [X] T031 [US1] Implement `plugins/gitsync/server/commands/gitSyncUpdater.ts` per contracts/api.md `gitSync.update`: lock the `git_syncs` row with `LOCK.NO_KEY_UPDATE`, require a new token when `GitSync.provider` or `GitSync.repositoryUrl` changes (FR-035), clear `GitSync.lastSyncedCommit` and the `GitSyncFile` rows and queue a `manual` run when repository, provider, branch or folder change, keep `Collection.gitSyncDirection` in step with `GitSync.direction`, and emit `gitSync.updated` with changed setting names and `tokenReplaced` only
- [X] T032 [US1] Implement the routes `gitSync.info`, `gitSync.test` (rate limited, one request, result not stored, stored token reused only when provider and repository URL are unchanged), `gitSync.create` and `gitSync.update` in `plugins/gitsync/server/api/gitSync.ts` per contracts/api.md "Common rules": load the collection from a UUID or slug and use `collection.id` afterwards, `authorize` before any data access, refuse with `403` when `TeamPreference.GitSync` is off as the contract states, respond with `presentGitSync`
- [X] T033 [US1] Register the API router in `plugins/gitsync/server/index.ts` (`Hook.API`)

### First import

- [X] T034 [P] [US1] Implement reading in `plugins/gitsync/server/helpers/GitSyncFileHelper.ts`: parse OKF front matter with `js-yaml` safe schema, read only `title` and `resource`, title fallback from the file name, ignore rules for `log.md`, `*.outline-conflict.md` and a root `index.md` with `okf_version`, per contracts/files.md and research.md R8; with `plugins/gitsync/server/helpers/GitSyncFileHelper.test.ts` including invalid front matter and front matter keys that try to set other properties (FR-019)
- [X] T035 [US1] Implement `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` per research.md R7 and R9: take `MutexLock` `gitSync:<id>` on `Redis.ephemeralClient` with extension, drain pending `GitSyncRun` rows oldest first, call `ensureActive` before each run and leave the run pending when it fails, and for an `initial` run list the folder at the branch head, read each Markdown file through the provider, and create documents in the linked collection with `documentCreator` under `createContext({ user: owner, authType: AuthenticationType.GIT, transaction })`, nested per contracts/files.md "Nesting" with placeholder documents, writing one `GitSyncFile` per document and never touching a document whose `collectionId` differs from the link's
- [X] T036 [US1] In `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` enforce the limits of research.md R10 (files per run, file size, bytes per run), record skipped files in `GitSyncRun.skipped` and truncation in `GitSyncRun.truncated`, set `GitSyncRun.status`, `GitSyncRun.filesChanged`, `GitSyncRun.afterCommit`, `GitSync.lastSyncedCommit`, `GitSync.lastSyncedAt`, `GitSync.state` and a redacted `GitSync.lastError` and `GitSyncRun.error`, emit `gitSync.run`, and log failures with link id, provider, method and redacted URL only (FR-018, FR-039, FR-040)
- [X] T037 [US1] Add image handling to `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` per contracts/files.md "Images": relative paths confined to the repository and read at the same commit through the provider, absolute URLs through `FileStorage.storeFromUrl` with `imagesOnly` and the `DocumentAttachment` size limit and no token, original reference kept on refusal or failure (FR-024)
- [X] T038 [US1] Register `GitSyncInboundTask` in `plugins/gitsync/server/index.ts` (`Hook.Task`)

### Client

- [X] T039 [P] [US1] Add `gitSyncDirection` to `server/presenters/collection.ts` and to the client model `app/models/Collection.ts` (contracts/api.md "Changes to existing responses")
- [X] T040 [P] [US1] Create the client model `app/models/GitSync.ts` and store `app/stores/GitSyncsStore.ts` (fetch by collection with `KeyedCoalescedFetch`, `test`, `create`, `update`; lookup by collection id through an `observable.map`, not a scan of `orderedData`), and register the store in `app/stores/RootStore.ts`
- [X] T041 [US1] Build `app/components/GitSync/GitSyncForm.tsx`: provider, repository URL, token, branch, folder, direction, author email choice, "Show repository on public shares", inline *Test connection* result with status code, categorised reason and excerpt, the warnings required by FR-010 before saving, the help text for *Other Git server* from research.md R3 "Risk", and a required token field when provider or URL is changed on an existing link
- [X] T042 [P] [US1] Build `app/components/GitSync/GitSyncWebhookDetails.tsx` showing the webhook URL and the secret returned by `gitSync.create`, with copy controls and the per-provider header from contracts/webhook.md "Verification"
- [X] T043 [US1] Add the "Git sync…" action for managers to `app/actions/definitions/collections.tsx`, opening `GitSyncForm` in a dialog and then `GitSyncWebhookDetails`; hidden when `gitSync.info` is unavailable, the workspace switch is off, or the user cannot update the collection
- [X] T044 [P] [US1] Add the workspace switch for `TeamPreference.GitSync` to `app/scenes/Settings/Security.tsx` (FR-001)

### Tests for User Story 1

- [X] T045 [US1] Write `plugins/gitsync/server/api/gitSync.test.ts` for info, test, create and update: reader and non-member get `403` on every mutating route, slug input stores the canonical collection id, URL credentials become the token and never appear in any response, second link on a collection is `400`, token required when repository or provider changes, workspace switch off gives `403`, no response contains the access token, test against `https://127.0.0.1/…` and `https://169.254.169.254/…` returns *destination not permitted* with no excerpt
- [X] T046 [US1] Write `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts` for the first import with a mocked provider: nesting from `runbooks/db/index.md` and `runbooks/db/failover.md`, placeholder parents, title fallback, skipped non-Markdown and oversized files, truncation at the file limit, relative and absolute images, an image path leaving the repository, and no run when the owner is suspended

**Checkpoint**: quickstart.md Scenario 1 passes. A link can be created and edited, and the folder is imported once.

---

## Phase 4: User Story 2 - Pushes to Git update Outline (Priority: P1)

**Goal**: An authenticated push notification updates, creates, re-nests and archives documents in the linked collection, in order, and open editors see the change live.

**Independent Test**: quickstart.md Scenarios 2 and 3. Push a commit that adds, modifies, renames and removes files and confirm the collection matches the folder within a minute; confirm every unauthenticated delivery gets the same `401` and queues nothing.

### Webhook endpoint

- [X] T047 [P] [US2] Implement `plugins/gitsync/server/webhooks/verify.ts` per contracts/webhook.md "Verification" and research.md R5: one verifier per provider selected only from the stored `GitSync.provider`, constant-time comparison with `safeEqual`, a dummy-key HMAC when the link is unknown; with `plugins/gitsync/server/webhooks/verify.test.ts` covering each provider, a missing header, a wrong signature, and a GitHub link sent only `X-Outline-Signature-256` or only `X-Gitlab-Token` (FR-012, SC-006)
- [X] T048 [P] [US2] Implement `plugins/gitsync/server/webhooks/parse.ts` per contracts/webhook.md "Fields read from provider payloads": extract only `ref`, `before`, `after` and path lists, classify non-push events, and compute `GitSyncRun.deliveryKey`; with `plugins/gitsync/server/webhooks/parse.test.ts`
- [X] T049 [US2] Widen the raw-body matcher `webhookPath` in `server/routes/api/index.ts` to also match `.webhooks/:id` (research.md R5), keeping the existing `.webhooks` routes working
- [X] T050 [US2] Implement `POST gitSync.webhooks/:webhookId` in `plugins/gitsync/server/api/gitSync.ts` per contracts/webhook.md: look up by `GitSync.webhookId`, identical `401` for unknown id, workspace switch off, missing header and wrong signature; dedicated `RateLimiterRedis` on `Redis.ephemeralClient` (per link after lookup, failed attempts per IP); after verification ignore other branches and non-push events, insert a pending `GitSyncRun` with normalised `GitSyncRun.changes` capped at the file limit, answer `200` on a duplicate `GitSyncRun.deliveryKey` without queuing, and schedule `GitSyncInboundTask` from `afterCommit` (FR-011 to FR-014, FR-017)

### Change detection and application

- [X] T051 [P] [US2] Implement `compare` in `plugins/gitsync/server/providers/GitHubProvider.ts` and extend `plugins/gitsync/server/providers/GitHubProvider.test.ts`
- [X] T052 [P] [US2] Implement `compare` in `plugins/gitsync/server/providers/GitLabProvider.ts` and extend `plugins/gitsync/server/providers/GitLabProvider.test.ts`
- [X] T053 [P] [US2] Implement `compare` in `plugins/gitsync/server/providers/GiteaProvider.ts` and extend `plugins/gitsync/server/providers/GiteaProvider.test.ts`
- [X] T054 [P] [US2] Implement `compare` in `plugins/gitsync/server/providers/GenericGitProvider.ts` and extend `plugins/gitsync/server/providers/GenericGitProvider.test.ts`
- [X] T055 [US2] In `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` handle `webhook` and `manual` runs per research.md R6: skip when `after` equals `GitSync.lastSyncedCommit`, confirm `after` is reachable from the branch or fail with `commit_not_on_branch`, use the stored path lists only when `before` equals `GitSync.lastSyncedCommit` and otherwise `compare(lastSyncedCommit, after)`, confine every path with `GitSyncPathHelper`, and read every file from the repository at `after`, never from the notification (FR-015, FR-016)
- [X] T056 [US2] In `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` resolve the target document per research.md R8 "Identity" and data-model.md "GitSyncFile" rules: `resource` `urlId` looked up with `collectionId`, `teamId` and `archivedAt: null` in the query itself, then `GitSyncFile.path`, otherwise create; a document already claimed in the run is not claimed again (FR-020, FR-021, SC-007)
- [X] T057 [US2] In `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` apply modifications with `documentUpdater` in replace mode, re-nest with `documentMover` when the path's parent changed, archive the documents of removed files with `Document.archiveWithCtx` and delete their `GitSyncFile` rows, each scoped to the linked collection and run as the owner with `AuthenticationType.GIT` (FR-015, FR-022, FR-023)
- [X] T058 [P] [US2] Implement `plugins/gitsync/server/tasks/GitSyncSweepTask.ts` (cron, every minute) per research.md R7: schedule links with pending runs and no lock, reset `running` runs older than their lock to `pending`; register it in `plugins/gitsync/server/index.ts`

### Tests for User Story 2

- [X] T059 [US2] Extend `plugins/gitsync/server/api/gitSync.test.ts` for the webhook route: accepted delivery creates one pending run, duplicate delivery creates none, other branch and tag push create none, every rejection case in contracts/webhook.md returns the same `401` body and creates no run, oversized body is `413`, the rate limit is `429`, a paused link stores the run
- [X] T060 [US2] Extend `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts`: add, modify and remove; rename of a file carrying `resource` keeps the same document id, comments and stars and re-nests it; `resource` naming a document in another collection leaves that document unchanged and creates a new one; `resource` naming an archived document creates a new one; two files naming one document; `docs/../../secrets.md` is skipped; a listed file missing at `after` is skipped and the run is `partial`; `after` not on the branch fails the run; two runs are applied in `createdAt` order; the persisted collaborative state is reloaded and decoded to confirm the new content and trailing paragraph

**Checkpoint**: quickstart.md Scenarios 2 and 3 pass. US1 and US2 together deliver continuous inbound sync.

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: On a two-way link, publishing, editing, moving and removing documents produces debounced commits; a file changed on both sides produces a conflict copy; *From Git only* collections are read-only in Outline.

**Independent Test**: quickstart.md Scenario 4.

### Provider clients (write side)

- [X] T061 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitHubProvider.ts` as an atomic multi-file commit with a precondition on the previous state and no force update (research.md R3), and extend `plugins/gitsync/server/providers/GitHubProvider.test.ts`
- [X] T062 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitLabProvider.ts` with the same guarantees, and extend `plugins/gitsync/server/providers/GitLabProvider.test.ts`
- [X] T063 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GiteaProvider.ts` with the same guarantees, and extend `plugins/gitsync/server/providers/GiteaProvider.test.ts`
- [X] T064 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GenericGitProvider.ts` as a non-forced push, and extend `plugins/gitsync/server/providers/GenericGitProvider.test.ts`

### Outbound sync

- [X] T065 [P] [US3] Add an option to `OKFHelper.frontmatter` in `server/models/helpers/OKFHelper.ts` to write the member's id instead of their email in `generated.by` (research.md R11 "File content"), leaving existing exports unchanged, with a new collocated test `server/models/helpers/OKFHelper.test.ts` covering both forms
- [X] T066 [US3] Add writing to `plugins/gitsync/server/helpers/GitSyncFileHelper.ts`: render the OKF file (front matter always including `resource`, body from `DocumentHelper.toMarkdown`), compute `GitSyncFile.contentHash`, choose paths per contracts/files.md "Files written by Outline", and build the commit author, committer and message per contracts/files.md "Commits made by Outline" honouring `GitSync.authorEmailMode`; extend `plugins/gitsync/server/helpers/GitSyncFileHelper.test.ts` (FR-027, FR-028)
- [X] T067 [US3] Implement `plugins/gitsync/server/processors/GitSyncDocumentProcessor.ts` per research.md R11: the listed document events, ignore `authType: "git"`, find a two-way active link for the document's current or previous collection, debounce with `SET NX EX 60` on `Redis.ephemeralClient`, schedule `GitSyncOutboundTask` with a 60 second delay; register in `plugins/gitsync/server/index.ts` (FR-026, FR-030)
- [X] T068 [US3] Implement `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts` per research.md R11: take the link lock, call `ensureActive`, skip drafts and documents outside the linked collection, skip when hash and path equal the pairing, commit add, update or move (with descendants) guarded by `GitSyncFile.blobSha`, remove the file when the document is archived, deleted, unpublished or moved out, record an outbound `GitSyncRun` with `GitSyncRun.documentId` and `GitSyncRun.actorId`, update `GitSyncFile.blobSha`, `GitSyncFile.contentHash` and `GitSyncFile.lastCommit`, emit `gitSync.run`; register in `plugins/gitsync/server/index.ts`
- [X] T069 [US3] Add conflict handling to `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts`: when the precondition fails or the blob at the head differs, leave the Git file, commit `<name>.outline-conflict.md` beside it and set `GitSyncFile.conflictPath` and `GitSyncFile.conflictedAt` (FR-029)
- [X] T070 [US3] Update `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` for two-way links per research.md R11: skip files whose blob id at `after` equals `GitSyncFile.blobSha`, store `GitSyncFile.contentHash` after each applied file so the change is not committed back, commit the Outline version as a conflict copy before applying a Git change over an uncommitted Outline edit, and clear `GitSyncFile.conflictPath` when a push removes the conflict file (FR-029, FR-030)

### *From Git only* read-only

- [X] T071 [US3] Add `isCollectionContentEditable` to `server/policies/utils.ts` and apply it to the collection abilities in `server/policies/collection.ts` and the document abilities in `server/policies/document.ts` listed in research.md R12, leaving reading and commenting unchanged (FR-031)
- [X] T072 [US3] Make a direction change in `plugins/gitsync/server/commands/gitSyncUpdater.ts` re-authorise open editor connections through the mechanism used by `server/queues/processors/CollaborationAuthorizationProcessor.ts` (research.md R12)
- [X] T073 [US3] Add the *From Git only* read-only notice and the conflict notice to `app/scenes/Document/components/Notices.tsx`, reading `gitSyncDirection` from the collection and conflict state from `GitSyncsStore` through a narrow computed value
- [X] T074 [US3] Add `conflicts` loading to `app/stores/GitSyncsStore.ts` (keyed by document id in an `observable.map`) and the fields it needs to `app/models/GitSync.ts`
- [X] T075 [US3] Add the `gitSync.conflicts` schema to `plugins/gitsync/server/api/schema.ts` (see "Decisions made while generating tasks")
- [X] T076 [US3] Implement `gitSync.conflicts` in `plugins/gitsync/server/api/gitSync.ts`: readers of the collection, returns `{ documentId, path, conflictPath, conflictedAt }` for pairings with `GitSyncFile.conflictPath` set, nothing for anonymous or share access

### Tests for User Story 3

- [X] T077 [US3] Write `plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts` with a mocked provider: several edits give one commit with the latest content, first commit carries `resource`, re-parenting moves the file and its descendants, retitling keeps the path, drafts are not committed, a changed blob gives a conflict copy and an untouched Git file, a change applied from Git is not committed back, archive and move-out remove the file, *From Git only* links never commit, nothing is committed when the owner is suspended, and author and committer match contracts/files.md in both `GitSync.authorEmailMode` values
- [X] T078 [P] [US3] Extend `server/policies/document.test.ts` and `server/policies/collection.test.ts`: content abilities are false in a `from_git` collection for members and admins, reading and commenting stay allowed, and a `two_way` or unlinked collection is unchanged
- [X] T079 [US3] Extend `plugins/gitsync/server/api/gitSync.test.ts`: `documents.update` returns `403` in a `from_git` collection, and `gitSync.conflicts` is refused for non-readers

**Checkpoint**: quickstart.md Scenario 4 passes.

---

## Phase 6: User Story 4 - See where a collection is synced and why a sync failed (Priority: P2)

**Goal**: Readers see the badge and run outcomes; managers also see webhook details and redacted error detail; public shares show the repository only when a manager opted in.

**Independent Test**: quickstart.md Scenario 5.

- [X] T080 [P] [US4] Implement `plugins/gitsync/server/presenters/gitSyncRun.ts` as `presentGitSyncRun(run, { isManager })` per contracts/api.md "GitSyncRun"; `skipped` and `error` only for managers
- [X] T081 [US4] Add schemas for `gitSync.runs`, `gitSync.sync`, `gitSync.rotateSecret` and `gitSync.revealSecret` to `plugins/gitsync/server/api/schema.ts`
- [X] T082 [US4] Implement `gitSync.runs` (paginated, newest first, readers) and `gitSync.sync` (manager, rate limited, `400` while paused, queues a `manual` run) in `plugins/gitsync/server/api/gitSync.ts` per contracts/api.md
- [X] T083 [US4] Implement `gitSync.rotateSecret` and `gitSync.revealSecret` in `plugins/gitsync/server/api/gitSync.ts`: `readSecret` policy, `AuthenticationType.APP` only, rate limited, rotation overwrites `GitSyncCredential.webhookSecret` in place and emits `gitSync.updated` with `secretRotated` and no value (FR-006, FR-034, FR-039)
- [X] T084 [US4] Add the optional `gitSync: { repositoryUrl, branch, url }` summary to the public collection payload of `shares.info` in `server/routes/api/shares/shares.ts`, non-null only when `GitSync.showOnPublicShares` is true and the workspace switch is on; no other link field is included (FR-033)
- [X] T085 [P] [US4] Create `app/models/GitSyncRun.ts` and `app/stores/GitSyncRunsStore.ts`, register the store in `app/stores/RootStore.ts`, and add `sync`, `rotateSecret` and `revealSecret` to `app/stores/GitSyncsStore.ts`
- [X] T086 [P] [US4] Build `app/components/GitSync/GitSyncBadge.tsx`: "Synced with Git", repository URL, branch, last synced commit and time, state (active, paused, failing), *Open in Git* link; a public variant that takes only repository URL, branch and link and never opens the panel (FR-032, FR-033)
- [X] T087 [P] [US4] Build `app/components/GitSync/GitSyncRunListItem.tsx` (time, direction, commit, files changed, outcome, truncated; skipped files and error detail when present), memoised with stable props
- [X] T088 [US4] Build `app/components/GitSync/GitSyncPanel.tsx`: owner, paginated runs, whether the last sync failed; for managers also `GitSyncWebhookDetails` with reveal and rotate, last error (request and excerpt), *Sync now* and a link to edit settings
- [X] T089 [US4] Extend `app/components/GitSync/GitSyncWebhookDetails.tsx` with reveal and rotate controls for an existing link
- [X] T090 [US4] Show `GitSyncBadge` in `app/scenes/Collection/components/CollectionMeta.tsx` for linked collections, opening `GitSyncPanel`
- [X] T091 [US4] Show the public badge variant in `app/scenes/Shared/Collection.tsx` when the share payload carries `gitSync`
- [X] T092 [US4] Extend `plugins/gitsync/server/api/gitSync.test.ts`: reader output of `gitSync.info` and `gitSync.runs` has no `webhookUrl`, `lastError`, `skipped` or `error`; manager output has them with credentials redacted; reveal and rotate refuse readers and API-key authentication; the old secret fails verification after rotation; no Git sync route accepts share authentication
- [X] T093 [P] [US4] Extend `server/routes/api/shares/shares.test.ts`: the `gitSync` summary is absent by default, present with exactly three fields after opt-in, and absent when the workspace switch is off

**Checkpoint**: quickstart.md Scenario 5 passes.

---

## Phase 7: User Story 5 - Clear authorship in both directions (Priority: P3)

**Goal**: Revisions and activity that came from Git are labelled *via Git* with the commit's stated author and commit; commits made by Outline name the Outline editor.

**Independent Test**: quickstart.md Scenario 6.

- [X] T094 [US5] Let `Revision.createFromDocument` in `server/models/Revision.ts` accept optional source metadata merged with `authType` (data-model.md "Changes to existing models"), with a case in `server/models/Revision.test.ts`
- [X] T095 [US5] Add `commitInfo` to the read side of `plugins/gitsync/server/providers/GitProvider.ts` and implement it in `plugins/gitsync/server/providers/GitHubProvider.ts`, `GitLabProvider.ts`, `GiteaProvider.ts` and `GenericGitProvider.ts`, returning the commit's stated author name and web URL only; the author email is never returned (research.md R9)
- [X] T096 [US5] In `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` create a revision for each inbound change with `sourceMetadata` `{ authType: "git", createdByName, externalId, externalUrl }`, first creating a revision for any Outline edits newer than the latest revision, with the author name trimmed, stripped of control characters and limited to 255 characters (FR-025)
- [X] T097 [P] [US5] Add the *via Git* entry with the stated author name and a commit link to `authTypeSuffix` in `app/scenes/Document/components/History/utils.ts`, and render it in `app/scenes/Document/components/History/RevisionListItem.tsx` and `app/scenes/Document/components/History/EventListItem.tsx`; the commit URL passes through `sanitizeUrl`
- [X] T098 [US5] Make `server/queues/processors/NotificationsProcessor.ts` (and any task it schedules for document updates) treat events with `authType: "git"` as changes made by the link, so they are never presented or notified as the owner's or any member's own edit (FR-025)
- [X] T099 [US5] Extend `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts`: a commit whose author email equals an admin's email yields a revision with `authType: "git"` and the stated name, the admin is not a collaborator or editor of record because of it, pending Outline edits get their own earlier revision, and an over-long or control-character author name is cleaned

**Checkpoint**: quickstart.md Scenario 6 passes. Outbound author and committer were covered in T066 and T077.

---

## Phase 8: User Story 6 - Ownership and offboarding (Priority: P3)

**Goal**: A link pauses in both directions when its owner loses authority, managers are told, any manager can take over, and unlinking destroys the credentials.

**Independent Test**: quickstart.md Scenario 7.

- [X] T100 [US6] Extend `plugins/gitsync/server/commands/gitSyncPauser.ts` with `pause` (sets `GitSync.state` and `GitSync.pausedReason`, emits `gitSync.updated`, schedules the notification from `afterCommit`), and `takeOver` (locks the row, sets `GitSync.ownerId`, clears the pause, optionally replaces `GitSyncCredential.accessToken`, inserts a `takeover` run, emits `gitSync.updated` with `takenOverFrom`); make `ensureActive` call `pause` on the first failure caused by the owner (data-model.md "State transitions", research.md R13)
- [X] T101 [P] [US6] Implement `plugins/gitsync/server/tasks/GitSyncOwnerCheckTask.ts` running `ensureActive` for the links of a user, collection or team, and register it in `plugins/gitsync/server/index.ts`
- [X] T102 [US6] Implement `plugins/gitsync/server/processors/GitSyncOwnershipProcessor.ts` for the events in research.md R13, first confirming in `server/types.ts` and the collection membership routes which events a lowered or removed permission emits; register it in `plugins/gitsync/server/index.ts` (FR-036, SC-009)
- [X] T103 [P] [US6] Create `plugins/gitsync/server/email/templates/GitSyncPausedEmail.tsx` whose `beforeSend` reloads the recipient and returns false unless they still manage the collection; register it in `plugins/gitsync/server/index.ts` (`Hook.EmailTemplate`); the email contains no token, secret or webhook URL
- [X] T104 [US6] Implement `plugins/gitsync/server/tasks/GitSyncPausedNotificationsTask.ts` sending `GitSyncPausedEmail` to the collection's current managers, and register it in `plugins/gitsync/server/index.ts`
- [X] T105 [US6] Handle `takeover` runs in `plugins/gitsync/server/tasks/GitSyncInboundTask.ts`: compare from `GitSync.lastSyncedCommit` to the branch head, then continue with the runs stored while paused (FR-037)
- [X] T106 [US6] Implement `plugins/gitsync/server/commands/gitSyncDestroyer.ts` per contracts/api.md `gitSync.delete`: one transaction that hard-deletes the link, credentials, runs and pairings, clears `Collection.gitSyncDirection`, and emits `gitSync.deleted` through `destroyWithCtx` (FR-038)
- [X] T107 [US6] Add schemas for `gitSync.takeOver` and `gitSync.delete` to `plugins/gitsync/server/api/schema.ts` and implement both routes in `plugins/gitsync/server/api/gitSync.ts`; `gitSync.delete` works while the workspace switch is off; `gitSync.takeOver` never returns the stored token
- [X] T108 [P] [US6] Implement `plugins/gitsync/server/processors/GitSyncCollectionProcessor.ts`: collection archive and delete remove the link with `gitSyncDestroyer`; register it in `plugins/gitsync/server/index.ts`
- [X] T109 [P] [US6] Build `app/components/GitSync/GitSyncTakeOver.tsx`: explains the pause reason, recommends replacing the access token with an optional token field, never displays the stored one; add `takeOver` and `delete` to `app/stores/GitSyncsStore.ts`
- [X] T110 [US6] Show the paused state, *Take over* and *Unlink* (with confirmation that documents stay) in `app/components/GitSync/GitSyncPanel.tsx`
- [X] T111 [US6] Extend `plugins/gitsync/server/api/gitSync.test.ts`: take-over by a reader is `403`; after take-over the caller is owner, state is `active` and a `takeover` run exists; after delete the `git_syncs` and `git_sync_credentials` rows are gone, documents remain, `collections.gitSyncDirection` is null and the old webhook URL returns `401`; audit events `gitSync.created`, `gitSync.updated` and `gitSync.deleted` exist and contain no token or secret
- [X] T112 [US6] Write `plugins/gitsync/server/commands/gitSyncPauser.test.ts`: owner suspended, deleted, moved to another team or without *Manage* pauses the link with the matching `GitSync.pausedReason`; a paused link applies no inbound run and makes no outbound commit; pending runs survive the pause and are applied after take-over; the workspace switch off stops processing without changing `GitSync.state`
- [X] T113 [P] [US6] Write `plugins/gitsync/server/email/templates/GitSyncPausedEmail.test.ts` calling the template's send path directly and asserting the mailer is not called for a recipient who no longer manages the collection

**Checkpoint**: quickstart.md Scenario 7 passes. All user stories are functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Retention, leak checks and full validation

- [X] T114 [P] Implement `plugins/gitsync/server/tasks/CleanupGitSyncRunsTask.ts` (cron, 30 day retention from research.md R10) and register it in `plugins/gitsync/server/index.ts`
- [X] T115 Write `plugins/gitsync/server/tasks/GitSyncRedaction.test.ts`: run a failing inbound and a failing outbound sync whose provider error echoes the token and the secret, then assert neither appears in `GitSync.lastError`, `GitSyncRun.error`, any `events` row or any `Logger` call (SC-008, FR-040)
- [X] T116 [P] Check every exported function and class under `plugins/gitsync/server/` and `app/components/GitSync/` for JSDoc, named exports and member order per `AGENTS.md`
- [X] T117 Run `yarn format`, `yarn lint` and `yarn tsc` from the repository root and fix what they report in the files this feature touched, starting with `plugins/gitsync/server/api/gitSync.ts`
- [X] T118 Run every test file listed in `specs/001-git-backed-collections/quickstart.md` "Automated checks" one at a time, plus the test files added by this task list, and fix failures; record the outcome in the pull request description, not in a new file
- [X] T119 Walk through `specs/001-git-backed-collections/quickstart.md` Scenarios 1 to 8 against a running instance (the `verify-outline` skill can launch one) and compare push-to-visible and edit-to-commit times with SC-001 and SC-002; report any scenario that could not be run and why

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (extends `GitSyncInboundTask`, the providers and `gitSync.ts`)
- **US3 (Phase 5)**: depends on US1; its echo and conflict handling (T070) also needs US2
- **US4 (Phase 6)**: depends on US1; shows richer data once US2 and US3 exist
- **US5 (Phase 7)**: depends on US2 (inbound changes to attribute)
- **US6 (Phase 8)**: depends on US1; T112's outbound assertion needs US3
- **Polish (Phase 9)**: depends on the stories being delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US5
                            │        └─► US3 (T070)
                            ├─► US3
                            ├─► US4
                            └─► US6
```

US4 and US6 can be built in parallel with US2 once US1 is done, as long as changes to the shared files `plugins/gitsync/server/api/gitSync.ts`, `plugins/gitsync/server/api/schema.ts`, `plugins/gitsync/server/api/gitSync.test.ts`, `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` and `plugins/gitsync/server/index.ts` are merged in order.

### Within Each Story

- Models and helpers before commands, commands before routes, routes before client
- Tasks that name the same file run in ID order
- Tests may be written with or after the code they cover, and must pass at the story's checkpoint

### Parallel Opportunities

- Phase 2: T004 to T007 together; T009 to T012 together after T008; T016 to T019 and T023 together
- US1: the four providers T024 to T027; client tasks T039, T040, T042, T044 alongside the server work
- US2: T047 and T048; the four `compare` tasks T051 to T054; T058
- US3: the four `commit` tasks T061 to T064 with T065; T078
- US4: T080, T085, T086, T087; T093
- US6: T101, T103, T108, T109; T113

---

## Parallel Example: User Story 1

```bash
# The four provider clients touch different files:
Task: "T024 GitHub read operations in plugins/gitsync/server/providers/GitHubProvider.ts"
Task: "T025 GitLab read operations in plugins/gitsync/server/providers/GitLabProvider.ts"
Task: "T026 Gitea read operations in plugins/gitsync/server/providers/GiteaProvider.ts"
Task: "T027 Generic read operations in plugins/gitsync/server/providers/GenericGitProvider.ts"

# Client work that does not depend on the routes being finished:
Task: "T039 gitSyncDirection in server/presenters/collection.ts and app/models/Collection.ts"
Task: "T040 app/models/GitSync.ts and app/stores/GitSyncsStore.ts"
Task: "T042 app/components/GitSync/GitSyncWebhookDetails.tsx"
Task: "T044 workspace switch in app/scenes/Settings/Security.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T047 plugins/gitsync/server/webhooks/verify.ts with verify.test.ts"
Task: "T048 plugins/gitsync/server/webhooks/parse.ts with parse.test.ts"
Task: "T051 to T054 compare in each provider file"
Task: "T058 plugins/gitsync/server/tasks/GitSyncSweepTask.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1
4. **Stop and validate** with quickstart.md Scenario 1
5. Keep `GIT_SYNC_ENABLED` off outside test installations: at this point a link imports once, cannot yet be removed through the API (US6) and does not enforce *From Git only* (US3)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → one-time import (MVP)
3. US2 → continuous inbound sync; the P1 scope is complete
4. US3 → two-way sync and read-only *From Git only*
5. US4 → badge and sync panel
6. US5 → attribution
7. US6 → pausing, take-over, unlink. Required before the feature is enabled by default, because it carries offboarding (G5) and credential destruction
8. Polish

### Parallel Team Strategy

After US1: one developer on US2 then US5, one on US3, one on US4 then US6. Coordinate on the shared files named under "User Story Dependencies".

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- Security requirements are in the task that builds the behaviour, not deferred: authorisation in T015 and T032, request filtering in T020, redaction in T017, verification in T047 and T050, collection scoping in T035 and T056, owner authority in T022
- Provider API details in research.md were not checked against live servers; each provider task includes checking current documentation
- UI strings use US English in full sentences and are not added to translation files by hand
- No new Markdown files outside `specs/`, and no new test directories
- Commit after each task or logical group; stop at any checkpoint to validate the story
