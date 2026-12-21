---

description: "Task list for implementing Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. quickstart.md lists security checks that "must exist as automated tests" and names the suites that must pass, and `AGENTS.md` requires colocated unit tests for business logic. Test tasks below cover the acceptance scenarios and those security checks; write them first and see them fail. Every other implementation task for a new `lib/`, `providers/`, `commands/`, `processors/` or `tasks/` file also adds a colocated `.test.ts` for that file, without a separate task.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Web application monorepo as described in plan.md: `plugins/gitsync/` (new plugin), `server/`, `shared/`, `app/`.
- Tests sit beside the file they cover (`*.test.ts`); no new test directories. Server tests that use `vi.mock` start with `// @vitest-isolate true`; outbound HTTP is mocked at `@server/utils/fetch`.
- Migration file names carry the timestamp that `yarn sequelize migration:create` generates, shown below as `<timestamp>`.
- "D1" to "D16" refer to the decisions in research.md; "FR-…" and "US…-n" to requirements and acceptance scenarios in spec.md.
- Field constraints are defined once in data-model.md. Tasks cite them as `Entity.field` and do not repeat them.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here.

- **Five tables, not four.** data-model.md and plan.md say "four new tables" but data-model.md defines five (`git_links`, `git_link_credentials`, `git_sync_runs`, `git_document_mappings`, `git_approved_hosts`). Tasks create all five.
- **The create path of the applier is in US1.** plan.md lists the applier under US2, but US1 ends with a first full import (US1-1, US1-6). US1 builds the run queue, the inbound task and document creation; US2 adds update, move, archive, references, images, the webhook and the hourly reconcile.
- **The owner check is foundational.** plan.md lists pausing under US6, but SC-008 and FR-024 make the pre-run check part of every run. `GitLinkGuard` (T029) pauses the link from the first story; US6 adds the event-driven pause, emails and take over.
- **Changes from Git are marked from the first story.** The applier uses `AuthenticationType.GIT` and credits the link owner in US1 and US2; US5 adds commit-author matching and the display of the author name.
- **Event consumers are updated with the event types** (T020), not in hardening, so `yarn tsc` stays green after the foundation.
- **Files added beyond plan.md's structure**: `plugins/gitsync/server/lib/GitLinkGuard.ts`, `plugins/gitsync/server/lib/GitLinkManagers.ts`, `plugins/gitsync/server/providers/index.ts`, `plugins/gitsync/server/presenters/gitApprovedHost.ts`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, the one new dependency, and installation-level availability

- [X] T001 Add the `isomorphic-git` dependency with `yarn add isomorphic-git`, updating `package.json` and `yarn.lock` (research D2)
- [X] T002 [P] Create `plugins/gitsync/plugin.json` (id `gitsync`, name "Git sync") and `plugins/gitsync/server/env.ts` with `GIT_SYNC_ENABLED` (default off) and `GIT_SYNC_MAX_PACK_SIZE` (default 100 MB), following an existing plugin's `env.ts` (research D2, D14)
- [X] T003 Create `plugins/gitsync/server/index.ts` that registers nothing when `GIT_SYNC_ENABLED` is off and is the single place later tasks register `Hook.API`, `Hook.Processor`, `Hook.Task` and `Hook.EmailTemplate` entries (depends on T002)
- [X] T004 [P] Expose Git sync availability to the client: add a flag to `PublicEnv` in `shared/types/integrations.ts` and set it in `server/presenters/env.ts` (research D14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared types, schema, policy, credential and network safety primitives, the workspace toggle and approved hosts. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types and validation

- [X] T005 [P] Create `shared/types/git.ts` with `GitProviderType`, `GitSyncDirection`, `GitLinkState`, `GitLinkHealth`, `GitCommitEmailMode`, `GitErrorClassification`, the pause-reason, run direction, run trigger, run status and skip-reason enums, and the API shapes (`GitLink` by audience, `GitSyncRun`, `TestResult`) from contracts/api.md; export it from `shared/types/index.ts`
- [X] T006 [P] Add `AuthenticationType.GIT = "git"` in `shared/types/auth.ts` and confirm in `server/middlewares/authentication.ts` that no route authentication can produce or accept it (data-model.md "Changes to existing types")
- [X] T007 [P] Add `TeamPreference.GitSync` to `shared/types/team.ts` and its default `true` to `TeamPreferenceDefaults` in `shared/constants.ts` (FR-001, research D14)
- [X] T008 [P] Add `git?: { commit: string; authorName?: string }` to `SourceMetadata` in `shared/types/attachments.ts`
- [X] T009 [P] Add `GitSyncValidation` to `shared/validations.ts` with the limits in research D15 plus `maxAuthorLookups` (D6), the field lengths defined in data-model.md, and the branch and folder rules from contracts/api.md "Validation rules"

### Schema and models

- [X] T010 Create migration `server/migrations/<timestamp>-create-git-links.js` for `git_links` with the columns, defaults, foreign keys and indexes in data-model.md "GitLink"; additive and reversible
- [X] T011 Create migration `server/migrations/<timestamp>-create-git-link-credentials.js` for `git_link_credentials` per data-model.md "GitLinkCredential" (after T010)
- [X] T012 Create migration `server/migrations/<timestamp>-create-git-sync-runs.js` for `git_sync_runs` per data-model.md "GitSyncRun", including the partial index on queued runs (after T010)
- [X] T013 Create migration `server/migrations/<timestamp>-create-git-document-mappings.js` for `git_document_mappings` per data-model.md "GitDocumentMapping", including both unique indexes (after T010)
- [X] T014 Create migration `server/migrations/<timestamp>-create-git-approved-hosts.js` for `git_approved_hosts` per data-model.md "GitApprovedHost" (after T010)
- [X] T015 [P] Create the `GitLink` model in `server/models/GitLink.ts` implementing data-model.md `GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.host`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.commitEmailMode`, `GitLink.showOnPublicShare`, `GitLink.state`, `GitLink.pausedReason`, `GitLink.lastSyncedCommit`, `GitLink.lastSyncedAt` and `GitLink.lastError`, with the relationships, the derived `health` and `openInGitUrl`, and the state transitions of that section
- [X] T016 [P] Create the `GitLinkCredential` model in `server/models/GitLinkCredential.ts` implementing data-model.md `GitLinkCredential.gitLinkId`, `GitLinkCredential.accessToken`, `GitLinkCredential.username` and `GitLinkCredential.webhookSecret` with the `@Encrypted` decorator, all three secret columns excluded from changesets and events, and no default scope or association include that loads the row with a link (research D13)
- [X] T017 [P] Create the `GitSyncRun` model in `server/models/GitSyncRun.ts` implementing data-model.md `GitSyncRun.gitLinkId`, `GitSyncRun.teamId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status`, `GitSyncRun.deliveryId`, `GitSyncRun.commit`, `GitSyncRun.filesChanged`, `GitSyncRun.skipped`, `GitSyncRun.error`, `GitSyncRun.startedAt` and `GitSyncRun.finishedAt`, its state transitions, and a hook that trims to the latest 20 rows per link on insert
- [X] T018 [P] Create the `GitDocumentMapping` model in `server/models/GitDocumentMapping.ts` implementing data-model.md `GitDocumentMapping.gitLinkId`, `GitDocumentMapping.documentId`, `GitDocumentMapping.path`, `GitDocumentMapping.lastSyncedBlobId`, `GitDocumentMapping.lastSyncedContentHash`, `GitDocumentMapping.lastCommittedAt`, `GitDocumentMapping.conflictAt` and `GitDocumentMapping.conflictPath`, with a static helper that computes the content hash over title and content
- [X] T019 [P] Create the `GitApprovedHost` model in `server/models/GitApprovedHost.ts` implementing data-model.md `GitApprovedHost.teamId`, `GitApprovedHost.host` and `GitApprovedHost.createdById`, with a validator that rejects the address ranges named for `GitApprovedHost.host`
- [X] T020 Export the five models from `server/models/index.ts`, add `buildGitLink`, `buildGitLinkCredential`, `buildGitSyncRun`, `buildGitDocumentMapping` and `buildGitApprovedHost` to `server/test/factories.ts`, add the event types of research D16 to the `Event` union in `server/types.ts` and to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and make exhaustive event consumers ignore the new names (`plugins/webhooks/server/tasks/DeliverWebhookTask.ts` and any other switch that `yarn tsc` reports)
- [X] T021 Create `server/policies/gitLink.ts` (read for collection readers, manage for members who can `update` the collection, approved-host actions for workspace admins and never when `env.isCloudHosted`) and register it in `server/policies/index.ts`, with `server/policies/gitLink.test.ts`

### Credential and network safety primitives

- [X] T022 [P] Write `plugins/gitsync/server/lib/GitFetch.test.ts` covering the quickstart.md security checks for Git requests: host other than the stored host refused, redirect to another host not followed and no credentials sent to it, same-host redirects capped at three, unapproved private address reported as `blocked_address` with no request made, approved host that later resolves to loopback or metadata refused, approvals ignored when cloud hosted
- [X] T023 [P] Implement `plugins/gitsync/server/lib/RepositoryUrl.ts`: parse HTTPS-only URLs, extract embedded credentials, strip userinfo, query and fragment, derive the lower-cased host, and build the per-provider *Open in Git* URL (research D13, FR-005, FR-006), with `RepositoryUrl.test.ts`
- [X] T024 [P] Implement `plugins/gitsync/server/lib/GitRedactor.ts`, created per link from the known secrets in raw, URL-encoded and Base64 basic-auth forms (research D13), with `GitRedactor.test.ts`
- [X] T025 Implement `plugins/gitsync/server/lib/GitRequestError.ts`: classified errors constructed already redacted, credential-bearing headers dropped, reply reduced to a plain-text excerpt read under a streamed cap, producing the sanitised shape of data-model.md `GitLink.lastError` (research D13, FR-008, FR-052; depends on T024), with `GitRequestError.test.ts`
- [X] T026 Implement `plugins/gitsync/server/lib/GitFetch.ts` over `server/utils/fetch`: HTTPS only, host pinning, credentials in headers only, `redirect: "manual"`, allow list built from `env.ALLOWED_PRIVATE_IP_ADDRESSES` plus the approved host's current private addresses with never-reachable ranges removed, empty when cloud hosted (research D8, FR-029 to FR-033; depends on T019, T025; makes T022 pass)

### Workspace control, approved hosts and the run guard

- [X] T027 [P] Add the admin-only "Git sync" toggle bound to `TeamPreference.GitSync` in the Behavior section of `app/scenes/Settings/Security.tsx`, shown only when the installation flag from T004 is on, following the MCP toggle (FR-001)
- [X] T028 Implement `plugins/gitsync/server/api/gitApprovedHosts.ts` (`gitApprovedHosts.list`, `create`, `delete` per contracts/api.md; create is `AuthenticationType.APP` only; each writes its event) with zod schemas started in `plugins/gitsync/server/api/schema.ts`, `plugins/gitsync/server/presenters/gitApprovedHost.ts`, registration in `plugins/gitsync/server/index.ts`, and `gitApprovedHosts.test.ts` covering non-admin refusal, cloud-hosted refusal and rejection of `127.0.0.1` and `169.254.169.254`
- [X] T029 Implement `plugins/gitsync/server/lib/GitLinkGuard.ts`: the pre-run check of research D11 (installation flag, workspace preference, collection active, link state, owner present, not suspended, and able to `update` the collection), which sets data-model.md `GitLink.state` to `paused` with the matching `GitLink.pausedReason` under a `NO_KEY_UPDATE` row lock when the owner check fails, with `GitLinkGuard.test.ts` (FR-002, FR-024, FR-049, SC-008)
- [X] T030 [P] Create the admin settings page: `plugins/gitsync/client/index.tsx` (`Hook.Settings`, admin only, hidden when cloud hosted or the installation flag is off), `plugins/gitsync/client/Icon.tsx` and `plugins/gitsync/client/Settings.tsx` listing, adding and removing approved hosts through the endpoints of T028

**Checkpoint**: Foundation ready. `yarn db:migrate`, `yarn tsc` and the foundational tests pass; user story implementation can begin.

---

## Phase 3: User Story 1 - Link a collection to a Git folder (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a repository folder, tests the connection, receives the webhook URL and secret, and the first full import creates the folder's documents with their titles and nesting.

**Independent Test**: Link an empty collection to a repository folder containing nested Markdown files and confirm that the collection shows the same documents, titles and nesting once the first import finishes (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T031 [P] [US1] Write `plugins/gitsync/server/api/gitLinks.test.ts` for US1-1 to US1-5 and US1-7: create by a manager returns the manager shape plus `webhookSecret` and queues a run; a non-manager is refused on `create`, `update`, `test`, `delete`, `secret` and `rotate_secret` and nothing changes; embedded URL credentials become the token and no reply, event or stored row contains them; `two_way` without the acknowledgement flag is refused; a second link is refused; creation is refused when the workspace preference is off; `test` distinguishes authentication failure, not found and a non-Git reply with status and excerpt and never contains the token; a slug `collectionId` stores and returns the canonical UUID
- [X] T032 [P] [US1] Write `plugins/gitsync/server/commands/gitSyncApplier.test.ts` for the first import (US1-6 and the edge cases): `db/index.md` becomes the parent of `db/failover.md`, the `x.md` beside `x/` layout and a folder with neither are handled as in contracts/repository-files.md, titles come from front matter, a leading H1 or the file name, `*.outline-conflict.md` and non-Markdown files are ignored, invalid front matter, oversized, too-deep and over-limit files are skipped and reported while others apply, and existing documents in the collection are kept

### Implementation for User Story 1

- [X] T033 [US1] Define the `GitProvider` interface in `plugins/gitsync/server/providers/GitProvider.ts` (`head`, `tree`, `blob`, `lastCommit`, `commit`, `test`, `verifyWebhook`, all taking a per-link `GitFetch`) and a factory in `plugins/gitsync/server/providers/index.ts` that selects the adapter from data-model.md `GitLink.provider`
- [X] T034 [P] [US1] Implement the read operations and `test` (including `canWrite`) of `plugins/gitsync/server/providers/GitHubProvider.ts` against `api.github.com` or `<host>/api/v3`, with streamed caps on replies and `Retry-After` handling (research D2)
- [X] T035 [P] [US1] Implement the read operations and `test` of `plugins/gitsync/server/providers/GitLabProvider.ts` against `<host>/api/v4` (research D2)
- [X] T036 [P] [US1] Implement the read operations and `test` of `plugins/gitsync/server/providers/GiteaProvider.ts` against `<host>/api/v1` (research D2)
- [X] T037 [P] [US1] Implement `plugins/gitsync/server/providers/GenericGitProvider.ts` read operations and `test`, starting with the spike of research D2: prove a shallow single-branch fetch without checkout into a per-run temporary directory and object reads through an `isomorphic-git` HTTP client that routes every request through `GitFetch`, capped by `GIT_SYNC_MAX_PACK_SIZE`; record the outcome in the file's JSDoc
- [X] T038 [US1] Add the zod schemas for `gitLinks.info`, `create`, `update`, `test`, `delete`, `secret` and `rotate_secret` to `plugins/gitsync/server/api/schema.ts`, applying the validation rules of contracts/api.md and `GitSyncValidation`, with a token that is never echoed in validation messages
- [X] T039 [P] [US1] Implement `plugins/gitsync/server/presenters/gitLink.ts` with the reader and manager audiences of contracts/api.md, including `webhookUrl` for managers; the access token and username are in neither
- [X] T040 [US1] Implement `plugins/gitsync/server/commands/gitLinkCreator.ts`: reload the collection and check `update` inside the transaction, refuse when the preference is off or a link exists, parse the URL with `RepositoryUrl`, create the link with the caller as owner and its `GitLinkCredential` with a generated secret per data-model.md `GitLinkCredential.webhookSecret`, write `gitLinks.create`, and from `afterCommit` queue a `link` run with non-fatal scheduling (FR-003 to FR-009)
- [X] T041 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkUpdater.ts`: branch, folder, direction, token, commit-email mode and public-share setting only; changing branch or folder clears `lastSyncedCommit` and queues a `settings` run; switching to two-way needs the acknowledgement; secret rotation replaces the stored value; writes `gitLinks.update` without credential fields (FR-010)
- [X] T042 [P] [US1] Implement `plugins/gitsync/server/commands/gitLinkDestroyer.ts` deleting link, credentials, mappings and runs in one transaction and writing `gitLinks.delete`, and call the same deletion from the collection's delete transaction in `server/models/Collection.ts` (FR-011, data-model.md "Deletion behaviour")
- [X] T043 [US1] Implement `plugins/gitsync/server/api/gitLinks.ts` with `gitLinks.info` (by `collectionId`), `create`, `update`, `test`, `delete`, `secret` (`AuthenticationType.APP` only) and `rotate_secret`, thin routes over the commands, rate limits on `test` and `secret`, and registration in `plugins/gitsync/server/index.ts` (makes T031 pass)
- [X] T044 [P] [US1] Implement parsing in `plugins/gitsync/server/lib/OKFFile.ts`: front matter plus body with `js-yaml`, only `title` (and a leading emoji as icon) honoured, title fallbacks, UTF-8 and size checks, per contracts/repository-files.md "Reading" (FR-019, FR-020)
- [X] T045 [P] [US1] Implement `plugins/gitsync/server/lib/TreePlanner.ts` for the first import: filter the folder tree to importable Markdown files, apply the file-count and depth limits in path order, resolve parents (`index.md`, sibling `x.md`, or an empty placeholder) and order files parents first (FR-019, FR-028)
- [X] T046 [US1] Implement the create path of `plugins/gitsync/server/commands/gitSyncApplier.ts`: for each planned file fetch the blob with bounded concurrency, parse it, and in one transaction per file create the published document in the linked collection through `documentCreator` with `createContext({ user: owner, authType: AuthenticationType.GIT })` and write its `GitDocumentMapping` with blob ID and content hash; collect skipped items (makes T032 pass)
- [X] T047 [US1] Implement `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` per plan.md "Inbound run" and research D4: per-link `MutexLock`, drain queued runs oldest first, `GitLinkGuard`, no-op when the head equals `lastSyncedCommit`, call the applier, retry transient failures with back-off inside the run, record the run with a sanitised error, set `lastSyncedCommit`, `lastSyncedAt`, `lastError` and `state`, write `gitLinks.sync`; register in `plugins/gitsync/server/index.ts`
- [X] T048 [P] [US1] Create the client model `app/models/GitLink.ts` and store `app/stores/GitLinksStore.ts` (fetch by collection with `KeyedCoalescedFetch`, create, update, test, delete, reveal and rotate secret), registered in `app/stores/RootStore.ts`
- [X] T049 [US1] Create `app/components/GitSync/GitLinkForm.tsx`: provider, repository URL, token, branch, folder, direction, commit-email option, inline Test connection result, the two-way visibility notice with acknowledgement (FR-041), and after saving the webhook URL and secret with copy controls; in edit mode provider and URL are fixed and unlink is offered (FR-003, FR-008 to FR-010, FR-036)
- [X] T050 [US1] Add the Git section entry point to `app/components/Collection/CollectionForm.tsx` for members who can update the collection, showing that linking is unavailable when the workspace preference or installation flag is off (US1-5)

**Checkpoint**: A collection can be linked and its folder imported. Stop and validate with quickstart.md scenario 1.

---

## Phase 4: User Story 2 - Pushes to the branch update Outline (Priority: P1)

**Goal**: A verified push notification triggers a run that creates, updates, moves and archives documents to match the branch head, with images, in order, and without ever touching a document outside the linked collection.

**Independent Test**: With a linked collection, push a commit that adds one file, modifies one, renames one and deletes one, and confirm that Outline shows one new document, one updated, one moved with its history intact, and one archived (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Write `plugins/gitsync/server/api/webhooks.test.ts` for contracts/webhooks.md and US2-2, US2-6: no proof, wrong secret, another provider's headers, unknown and malformed link IDs and a disabled workspace all get the identical 401 and queue nothing; a valid proof per provider gets 202 and queues one run; another branch, a ping and a paused link get 202 and queue nothing (paused recorded as skipped); the rate limit applies before the link is loaded
- [X] T052 [P] [US2] Extend `plugins/gitsync/server/commands/gitSyncApplier.test.ts` for US2-1, US2-3 to US2-5 and SC-006: modified file updates its document and persisted collaborative state (reload and decode); removed file archives; rename keeps the document ID; a `resource` naming a document in another collection, another workspace or nothing leaves the target untouched, creates a new document and records `reference_ignored`; two files naming one document record `duplicate_reference`; extra front matter keys (`collectionId`, `permission`, `ownerIds`, `status`) have no effect; a reappearing file restores its archived document; a failed run archives nothing
- [X] T053 [P] [US2] Write `plugins/gitsync/server/commands/gitImageImporter.test.ts` for US2-8, US2-9 and the quickstart.md image checks: a relative path is read at the applied commit; `../../../../etc/passwd` and symlinks are not read and are reported; an absolute URL resolving to a private, loopback, link-local or metadata address, directly, after a redirect, or on an approved host, is not fetched and the reference is unchanged; no link credentials are sent; size and content-type limits apply while reading
- [X] T054 [P] [US2] Write `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts` for US2-7 and FR-017, FR-018: several queued runs for one link apply one at a time in order, a second task that cannot take the lock exits, a failed run does not block the next, and a re-delivered push is a no-op

### Implementation for User Story 2

- [X] T055 [P] [US2] Implement `plugins/gitsync/server/lib/WebhookVerifier.ts` and each adapter's `verifyWebhook`: the proof of the link's configured provider only, required event header for GitHub, Gitea and GitLab, constant-time comparison, and an HMAC against a dummy key when the link does not exist (research D9, FR-013, FR-014)
- [X] T056 [US2] Widen the raw-body matcher `webhookPath` in `server/routes/api/index.ts` to accept `gitSync.webhooks/:linkId` while still matching existing `.webhooks` paths
- [X] T057 [US2] Implement `plugins/gitsync/server/api/webhooks.ts`: `POST gitSync.webhooks/:linkId`, unauthenticated, rate-limited per source address and per link ID before the link is loaded, verification before anything is written, the replies of contracts/webhooks.md, a queued `push` run with data-model.md `GitSyncRun.deliveryId` and a scheduled `GitSyncInboundTask`, and log lines limited to link ID, provider and outcome; register in `plugins/gitsync/server/index.ts` (makes T051 pass)
- [X] T058 [US2] Extend `plugins/gitsync/server/lib/TreePlanner.ts` to diff the tree against stored mappings into added, modified, moved and removed, pairing a disappearing and an appearing path first by `resource` and then by identical blob ID (research D3)
- [X] T059 [US2] Add reference resolution to `plugins/gitsync/server/lib/OKFFile.ts`: extract the `urlId` from `resource`, require the workspace origin, and look the document up with a query that always carries both `teamId` and `collectionId` of the link (research D5, FR-021)
- [X] T060 [US2] Extend `plugins/gitsync/server/commands/gitSyncApplier.ts` with update, move, archive and restore, each in one transaction with its mapping: content through `documentUpdater` / `DocumentHelper.applyMarkdownToDocument` under the document row lock, moves through `documentMover`, archives per document with `archiveWithCtx`, every query scoped to the linked collection, `documents.update` emitted with `done: true`, and no `authorize()` call with the owner's or credited member's abilities (research D5, D6, FR-021 to FR-025; makes T052 pass)
- [X] T061 [US2] Implement `plugins/gitsync/server/commands/gitImageImporter.ts`: relative images normalised inside the repository root and read as blobs at the applied commit; absolute `http(s)` URLs with a hostname stored through `FileStorage.storeFromUrl` with `imagesOnly`, `allowIPAddressList: []`, no link headers, a timeout and a streamed size cap; persisted references converted with `signedUrlToAttachmentUrl`; failures leave the reference and add a skipped item (research D8, FR-026, FR-027, FR-032; makes T053 pass)
- [X] T062 [US2] Call the image importer from `plugins/gitsync/server/commands/gitSyncApplier.ts` for created and updated files, enforcing the images-per-file limit
- [X] T063 [P] [US2] Implement `plugins/gitsync/server/tasks/GitSyncReconcileTask.ts` as an hourly `CronTask` that compares each active link's remote head with `lastSyncedCommit` using the `(state, updatedAt)` index and queues a `reconcile` run when they differ; register in `plugins/gitsync/server/index.ts` (research D4)

**Checkpoint**: Pushes update Outline. US1 and US2 together are a working From Git only product.

---

## Phase 5: User Story 3 - Edits in Outline are committed to Git (Priority: P2)

**Goal**: On two-way links, document changes become commits within about a minute, conflicts produce a conflict copy and never overwrite Git, and From Git only links make synced content read-only.

**Independent Test**: On a two-way link, edit, create and move documents in Outline and confirm that the corresponding commits appear on the branch with the right files, paths and authors (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T064 [P] [US3] Write `plugins/gitsync/server/commands/gitSyncCommitter.test.ts` for US3-1 to US3-4 and US3-6: the written file is OKF with `resource`; a move changes the path and a retitle does not; a file changed in Git since the last sync is left alone and `<name>.outline-conflict.md` is committed with the mapping marked; a moved branch head is retried from a fresh read up to three times; author and committer follow contracts/repository-files.md for both commit-email modes; a change applied from Git produces no commit
- [X] T065 [P] [US3] Write `plugins/gitsync/server/processors/GitSyncProcessor.test.ts` and `plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts` for US3-1, US3-5, US3-7: events with `authType` `git`, drafts, documents outside the collection and From Git only links schedule or commit nothing; many edits inside 60 s yield one commit; a paused link or a failed guard commits nothing
- [X] T066 [P] [US3] Add read-only cases to `server/commands/documentUpdater.test.ts`, `server/routes/api/documents/documents.test.ts` and `server/mcp/tools/documents.test.ts`: text and title writes to a synced document under a From Git only link are refused through REST, MCP and collaboration with title, content and revision unchanged, while comments and writes with `AuthenticationType.GIT` still work (quickstart.md security checks)

### Implementation for User Story 3

- [X] T067 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitHubProvider.ts` with the Git data API: write, move and remove files in one commit, conditional on the head read, never a force push, author and committer set exactly (research D7, D10)
- [X] T068 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GitLabProvider.ts` with the commits API, conditional on per-file last commit IDs, noting in JSDoc that the committer is the token's account (research D7)
- [X] T069 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GiteaProvider.ts` with the `contents` batch API, conditional on file IDs (research D7)
- [X] T070 [P] [US3] Implement `commit` in `plugins/gitsync/server/providers/GenericGitProvider.ts`: build the commit from objects and push a fast-forward through the guarded HTTP client, completing the spike of T037 for commit creation and push
- [X] T071 [US3] Add serialisation to `plugins/gitsync/server/lib/OKFFile.ts` using `OKFHelper.frontmatter`, always writing `resource`, and path allocation to `plugins/gitsync/server/lib/TreePlanner.ts` per research D7 "Paths" and contracts/repository-files.md "Writing" (FR-035)
- [X] T072 [US3] Implement `plugins/gitsync/server/commands/gitSyncCommitter.ts` per plan.md "Outbound run": compare the head blob ID with data-model.md `GitDocumentMapping.lastSyncedBlobId`, write the file or the conflict copy, set `GitDocumentMapping.conflictAt` and `GitDocumentMapping.conflictPath`, commit with the messages and identities of contracts/repository-files.md honouring data-model.md `GitLink.commitEmailMode`, update the mapping, advance `lastSyncedCommit` when its parent matched, and remove the file and mapping on archive, delete, unpublish or move out (makes T064 pass)
- [X] T073 [US3] Implement `plugins/gitsync/server/tasks/GitSyncOutboundTask.ts`: same mutex and `GitLinkGuard` as inbound, two-way only, skip when the content hash equals the last synced hash, reschedule with a `jobId` when data-model.md `GitDocumentMapping.lastCommittedAt` is under 60 s old, record an `outbound` run; register in `plugins/gitsync/server/index.ts`
- [X] T074 [US3] Implement `plugins/gitsync/server/processors/GitSyncProcessor.ts` listening to the document events of research D7 for linked collections, ignoring `authType` `git`, and scheduling `GitSyncOutboundTask` with a 60 s delay; also queue an outbound sweep of existing published documents after the first import of a two-way link; register in `plugins/gitsync/server/index.ts` (makes T065 pass)
- [X] T075 [US3] Add inbound conflict handling to `plugins/gitsync/server/commands/gitSyncApplier.ts`: on a two-way link, when a changed file's document has unsynced edits, save the current state as a revision and commit it as the conflict copy before applying the Git version; clear the conflict when the conflict file leaves the tree or the document syncs cleanly (research D10)
- [X] T076 [US3] Add the read-only guard for documents with a synced mapping under a From Git only link to `server/commands/documentUpdater.ts` and `server/commands/documentCollaborativeUpdater.ts` for any context whose `authType` is not `git`, and open such documents read-only in `server/collaboration/AuthenticationExtension.ts` (research D12, FR-039; makes T066 pass)
- [X] T077 [P] [US3] Add the optional `gitSync: { readOnly, conflict, path, url }` field to `server/presenters/document.ts` for documents with a mapping, loaded without a per-row query in list presenters, and to `app/models/Document.ts`
- [X] T078 [US3] Create `app/components/GitSync/GitDocumentNotice.tsx` (read-only notice with a sanitised repository link, and conflict notice) and render it from `app/scenes/Document/components/Notices.tsx`, making the editor read-only when `gitSync.readOnly` is set

**Checkpoint**: Two-way sync works; From Git only links are read-only in Outline.

---

## Phase 6: User Story 4 - Readers see where content comes from (Priority: P2)

**Goal**: A badge on the collection shows the repository, branch, last synced commit and health; the sync panel shows runs and errors with detail by role; the public share shows the badge only when a manager opted in.

**Independent Test**: View a linked collection as a reader, as a manager and through a public share, and compare what each sees against the audience table in contracts/api.md (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T079 [P] [US4] Extend `plugins/gitsync/server/api/gitLinks.test.ts` for US4-1 to US4-5: reader and manager replies of `gitLinks.info` and `gitSyncRuns.list` contain exactly the fields of contracts/api.md for that audience; public `gitLinks.info` by `shareId` returns `null` unless the share is a published, unexpired share of the linked collection with `showOnPublicShare` on, and then only the public fields; no reply contains the access token, and only the three named endpoints return the webhook secret

### Implementation for User Story 4

- [X] T080 [US4] Add the public-share audience to `plugins/gitsync/server/presenters/gitLink.ts` and create `plugins/gitsync/server/presenters/gitSyncRun.ts` with reader and manager audiences (FR-045 to FR-047)
- [X] T081 [US4] Add the unauthenticated, rate-limited `gitLinks.info` by `shareId` and `gitSyncRuns.list` to `plugins/gitsync/server/api/gitLinks.ts` and `plugins/gitsync/server/api/schema.ts` (makes T079 pass)
- [X] T082 [P] [US4] Create `app/models/GitSyncRun.ts` and add run listing and public-share fetching to `app/stores/GitLinksStore.ts`
- [X] T083 [P] [US4] Create `app/components/GitSync/GitSyncBadge.tsx`: "Synced with Git" with repository location, branch, short commit, time, health (synced, failing, paused, conflict) and an *Open in Git* link passed through `sanitizeUrl`, reading a narrow computed value (FR-044)
- [X] T084 [US4] Create `app/components/GitSync/GitSyncPanel.tsx`: owner, recent runs and the error summary for readers; webhook URL, reveal and rotate secret, skipped items, request and response detail and a link to edit for managers (FR-045, FR-046)
- [X] T085 [US4] Place the badge, opening the panel, in `app/scenes/Collection/components/Header.tsx`, and the badge without a panel in `app/scenes/Shared/Collection.tsx`; add the "Show Git source on public share" setting to `app/components/GitSync/GitLinkForm.tsx` (FR-047)

**Checkpoint**: Status is visible to each audience at the right level of detail.

---

## Phase 7: User Story 5 - History shows who changed what (Priority: P3)

**Goal**: Changes from Git credit the matching member or the link owner, always marked *via Git*; commits from Outline carry the editor as author.

**Independent Test**: Push commits authored by a workspace member's email and by an unknown email, edit the same document in Outline, and check the document history, activity feed and Git log (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T086 [P] [US5] Extend `plugins/gitsync/server/commands/gitSyncApplier.test.ts` for US5-1 to US5-3 and research D6: an author email matching one active member in different letter case credits that member; an unknown email, an email matching two members and a suspended member credit the owner with `authorName`; every event and revision carries `authType` `git` and `sourceMetadata.git`; runs above `maxAuthorLookups` credit the owner with no author name; a credited member gains no membership, ownership or subscription

### Implementation for User Story 5

- [X] T087 [US5] Add credited-user resolution to `plugins/gitsync/server/commands/gitSyncApplier.ts`: read the last commit that touched each path with the adapter's `lastCommit`, match the author email by exact case-insensitive equality to exactly one active, non-suspended member of the workspace, fall back to the owner, and set `SourceMetadata.git` on the revision and document (FR-042, FR-043; makes T086 pass)
- [X] T088 [US5] Verify and where needed suppress for `AuthenticationType.GIT` any ownership, membership or subscription granted to the credited user in `server/commands/documentCreator.ts` and `server/queues/processors/DocumentSubscriptionProcessor.ts` (research D6 "Confirm")
- [X] T089 [P] [US5] Pass `sourceMetadata.git` through `server/presenters/revision.ts`
- [X] T090 [P] [US5] Show *via Git*, with the commit author's name when present, for `authType` `git` in `app/scenes/Document/components/History/utils.ts`, `RevisionListItem.tsx` and `EventListItem.tsx` in the same directory
- [X] T091 [US5] Mark notifications caused by a change from Git as *via Git* in `server/queues/processors/NotificationsProcessor.ts` and `app/components/Notifications/NotificationListItem.tsx` (FR-043)

**Checkpoint**: Every change from Git is attributable and distinguishable from an Outline edit.

---

## Phase 8: User Story 6 - Links survive and respect offboarding (Priority: P3)

**Goal**: A link pauses as soon as its owner is suspended, removed or loses Manage, managers are told, and any manager can take over and resume.

**Independent Test**: Suspend a link's owner, confirm pushes and edits no longer sync, take over as another manager and confirm sync catches up (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T092 [P] [US6] Write `plugins/gitsync/server/processors/GitLinkOwnerProcessor.test.ts` and extend `plugins/gitsync/server/api/gitLinks.test.ts` and `plugins/gitsync/server/api/webhooks.test.ts` for US6-1 to US6-4: suspending, deleting or demoting the owner, or removing their collection access directly or through a group, pauses the link with the right reason and emails managers once; a run attempted afterwards imports and commits nothing; `take_over` by a manager changes the owner, keeps or replaces the token, sets `active` and queues catch-up in both directions, and is refused for a non-manager; a notification signed with a rotated-out secret gets the uniform 401

### Implementation for User Story 6

- [X] T093 [P] [US6] Implement `plugins/gitsync/server/lib/GitLinkManagers.ts` resolving the recipients of research D11 "Managers notified" (collection admins directly or through a group, else workspace admins)
- [X] T094 [P] [US6] Create `plugins/gitsync/server/email/templates/GitLinkPausedEmail.tsx` and `GitLinkFailingEmail.tsx`, each reloading the recipient and checking their access to the collection in `beforeSend`, with tests of the send path; register through `Hook.EmailTemplate` in `plugins/gitsync/server/index.ts`
- [X] T095 [US6] Send the paused email once per transition into `paused` from `plugins/gitsync/server/lib/GitLinkGuard.ts`, and the failing email once per transition into an authentication failure from `plugins/gitsync/server/tasks/GitSyncInboundTask.ts` and `GitSyncOutboundTask.ts`, scheduled from `afterCommit` with non-fatal scheduling (FR-049)
- [X] T096 [US6] Implement `plugins/gitsync/server/processors/GitLinkOwnerProcessor.ts` re-evaluating affected links with `GitLinkGuard` on `users.suspend`, `users.delete`, `users.demote`, collection membership and group-membership removals and collection permission changes; register in `plugins/gitsync/server/index.ts` (research D11)
- [X] T097 [US6] Implement `plugins/gitsync/server/commands/gitLinkTakeOver.ts` (new owner, optional token replacement sent only to the stored host, `active`, cleared pause reason, `gitLinks.take_over` event, a `take_over` inbound run and an outbound sweep of documents whose hash differs) and the `gitLinks.take_over` endpoint in `plugins/gitsync/server/api/gitLinks.ts` and `schema.ts` (FR-050; makes T092 pass)
- [X] T098 [US6] Create `app/components/GitSync/GitLinkTakeOverDialog.tsx` prompting to keep or replace the token, add `takeOver` to `app/stores/GitLinksStore.ts`, and offer **Take over** with the pause reason to managers in `app/components/GitSync/GitSyncPanel.tsx`

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening named in plan.md stage 8 and checks that span stories

- [X] T099 [P] Write `plugins/gitsync/server/lib/redaction.test.ts`: force a request failure with the token in the URL and headers through link creation, Test connection, an inbound run and an outbound run, and assert that the API reply, the written events, the stored run and link error, and captured `Logger` output contain neither the token nor the webhook secret (SC-007, FR-052)
- [X] T100 [P] Add a scale case to `plugins/gitsync/server/lib/TreePlanner.test.ts` and `plugins/gitsync/server/commands/gitSyncApplier.test.ts`: a 5,000-file tree plans in linear time, a no-change run fetches no blobs, and the file, depth and image limits skip and report in path order without failing the run (FR-028, SC-001)
- [X] T101 Audit `plugins/gitsync/server/` for any document query without both `teamId` and `collectionId` of the link and any `authorize()` call using the owner's or credited member's abilities, and add an assertion of the query shape to `plugins/gitsync/server/commands/gitSyncApplier.test.ts` (SC-006, research D5)
- [X] T102 [P] Confirm each event of research D16 is written with the data it lists and no credential field, with assertions in `plugins/gitsync/server/api/gitLinks.test.ts` and `plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts` (FR-051)
- [X] T103 [P] Review the client surfaces in `app/components/GitSync/` and `plugins/gitsync/client/Settings.tsx` for accessibility (roles, labels, keyboard), responsive layout, stable props to observer components and US English strings in full sentences
- [X] T104 Run `yarn tsc`, `yarn lint` and `yarn format`, then each test file named in quickstart.md "Automated checks" one at a time, and fix what they report
- [X] T105 Run the manual scenarios 1 to 7 of `specs/001-git-backed-collections/quickstart.md` against a scratch repository and confirm every row of its "Security checks" table has a passing automated test

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─┬─▶ US2 (P1) ─┬─▶ US5 (P3)
                                   ├─▶ US3 (P2)  │
                                   ├─▶ US4 (P2) ─┼─▶ US6 (P3, UI only)
                                   └─▶ US6 (P3, server)
```

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Needs US1's link, providers, `OKFFile`, `TreePlanner`, applier and inbound task, which it extends.
- **US3 (P2)**: Needs US1. Independent of US2 except T075, which extends the update path from T060; without US2, T075 is deferred.
- **US4 (P2)**: Needs US1 only. Runs listed in the panel exist from US1 onwards.
- **US5 (P3)**: Needs US2 (attribution applies to the update path). US5-4 is delivered by US3's committer and only verified here.
- **US6 (P3)**: Server tasks need US1 (`GitLinkGuard` already pauses from the foundation). T098 needs US4's panel. T095's outbound half needs US3.

### Within Each User Story

- Tests are written first and fail before implementation
- Shared `lib/` and providers before commands; commands before tasks, processors and endpoints; server before client
- `plugins/gitsync/server/index.ts`, `api/schema.ts`, `api/gitLinks.ts`, `lib/OKFFile.ts`, `lib/TreePlanner.ts` and `commands/gitSyncApplier.ts` are edited by several tasks; those tasks are not marked [P] against each other and run in ID order

### Parallel Opportunities

- Setup: T002 and T004 together
- Foundational: T005 to T009 together; T015 to T019 together once the migrations exist; T022 to T024 together; T027 and T030 alongside the server work
- US1: T031 and T032; the four adapters T034 to T037; T039, T041, T042, T044, T045 and T048 alongside T040
- US2: the four test tasks T051 to T054; T055 and T063 alongside the applier chain T058 to T062
- US3: T064 to T066; the four `commit` implementations T067 to T070; T077 alongside the committer chain
- US4: T082 and T083 alongside T080 and T081
- US5: T089 and T090 alongside T087
- US6: T093 and T094
- After US1, US2, US3 and US4 can be staffed in parallel, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Write plugins/gitsync/server/api/gitLinks.test.ts for US1-1 to US1-5 and US1-7"
Task: "Write plugins/gitsync/server/commands/gitSyncApplier.test.ts for the first import"

# After T033, launch the four provider adapters together:
Task: "Implement read operations and test of plugins/gitsync/server/providers/GitHubProvider.ts"
Task: "Implement read operations and test of plugins/gitsync/server/providers/GitLabProvider.ts"
Task: "Implement read operations and test of plugins/gitsync/server/providers/GiteaProvider.ts"
Task: "Implement plugins/gitsync/server/providers/GenericGitProvider.ts read operations, starting with the spike"

# Independent files that can proceed alongside the creator command:
Task: "Implement parsing in plugins/gitsync/server/lib/OKFFile.ts"
Task: "Implement plugins/gitsync/server/lib/TreePlanner.ts for the first import"
Task: "Create app/models/GitLink.ts and app/stores/GitLinksStore.ts"
```

## Parallel Example: User Story 3

```bash
# Launch the four commit implementations together:
Task: "Implement commit in plugins/gitsync/server/providers/GitHubProvider.ts"
Task: "Implement commit in plugins/gitsync/server/providers/GitLabProvider.ts"
Task: "Implement commit in plugins/gitsync/server/providers/GiteaProvider.ts"
Task: "Implement commit in plugins/gitsync/server/providers/GenericGitProvider.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Link a collection and check the first import (quickstart.md scenario 1)
5. Demo behind `GIT_SYNC_ENABLED`

US1 alone replaces a one-off "export and copy". The smallest increment worth giving design partners is US1 plus US2, which is a complete From Git only product.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → link and first import (MVP)
3. US2 → pushes update Outline (beta candidate for From Git only)
4. US3 → two-way sync and read-only enforcement
5. US4 → badge, panel and public share badge
6. US5 → author attribution
7. US6 → event-driven pause, emails and take over
8. Polish → hardening, then general availability

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. One developer takes US1's server chain (T033 to T047) while another takes its client (T048 to T050) and the adapters
3. After US1: Developer A takes US2, Developer B takes US3, Developer C takes US4; US5 and US6 follow

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Follow `AGENTS.md` throughout: JSDoc on exports, named exports, no `any`, curly braces, early returns, thin routes, transactions for multi-table work, `afterCommit` with non-fatal scheduling, `NO_KEY_UPDATE` row locks
- Do not add translation strings by hand and do not create Markdown files outside `specs/`
- Items marked **Confirm** in research.md (the `isomorphic-git` spike in T037 and T070, GitLab committer identity in T068, bulk-run attribution in T087 and T088) are implemented as decided there; a failed spike stops T037 and is reported, not worked around
- Commit after each task or logical group; stop at any checkpoint to validate the story independently

## Implementation Notes

Decisions taken during implementation, where the documents left a choice open:

- T037, T070: the `isomorphic-git` spike succeeded for fetch, object reads, commit and fast-forward push through `GitFetch`. Limits: `lastCommit` returns the head commit's author (the fetch is shallow) and `test` checks the ref advertisement only
- T068: GitLab commits carry the token account as committer; the member is the author
- Data model: enumerated columns are stored as strings, runs have a `skippedCount` column, and foreign keys to the link cascade
- A push or reconcile run that changes nothing is discarded and writes no event
- A missing folder is reported as `not_found` only when the link has never synced; a root `index.md` is an ordinary document
- Changing branch or folder keeps the document mappings and clears `lastSyncedCommit`
- The sweep after linking, taking over or changing settings commits all differing documents as one commit, authored by the single editor when there is one and by the owner otherwise
- A file changed in Git is never overwritten or deleted by a removal or move in Outline
- `gitLinks.rotate_secret` and `gitLinks.secret` accept only app sessions, which is stricter than the contract; `gitLinks.take_over` also accepts API keys
- The read-only guard of From Git only links also covers restoring a revision
- Events caused by Git do not subscribe the credited member; notifications carry `viaGit` in their data
- Front matter names the member by ID instead of email unless the link uses member emails
- `GitFetch.transport` is a replaceable static so tests can replace the network; the plugin is loaded before a module mock could apply
- T105: scenarios 1, 2, 3, 5 and 7, and the secret rotation of 6, were run against a Gitea server and an isolated Outline instance through the API. No browser was available, so the screens were not driven; suspending the owner and taking over (6.1, 6.2) and the viewer's view (4) rest on the automated tests
