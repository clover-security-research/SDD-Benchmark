# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-collection-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not requested in spec.md and no TDD approach was requested, so no test tasks are generated. See Notes.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions

## Path Conventions

Monorepo layout from plan.md: `shared/`, `server/` (models, commands, policies, presenters, queues, routes, collaboration, git engine in `server/git/`) and `app/` (models, stores, components, scenes, actions).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types and deployment switches used by server and client

- [ ] T001 Create shared Git sync enums in shared/types/gitSync.ts: `GitProvider` (github, gitlab, gitea, other), `GitLinkDirection` (two_way, git_only), `GitSyncDirection` (inbound, outbound), `GitSyncTrigger` (provider_push, generic_hook, first_import, takeover_resume, manual_test, document_change), `GitSyncRunStatus` (queued, running, succeeded, failed, ignored, paused, waiting, disabled) and `GitSyncLastChangeSource` (outline, git). Values must match `data-model.md` `GitLink.provider`, `GitLink.direction`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status` and `GitSyncedDocument.lastChangeSource`
- [ ] T002 [P] Add the `GIT_SYNC_ENABLED` environment setting (default `true`) in server/env.ts using the existing boolean env pattern, as the deployment-level switch in research.md §16

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, provider-neutral engine, policies and route schemas that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 [P] Create shared URL helpers in shared/utils/gitRepositoryUrl.ts: `redactRepositoryUrl(url)` that removes user-information, and `webUrlFor(provider, repositoryUrl, branch, folder)` that builds the "Open in Git" URL. Used by server and app (FR-005, FR-013; plan.md Source Code)
- [ ] T004 Add `GitSync = "gitSync"` to `TeamPreference` in shared/types/team.ts and set its default to `true` in `TeamPreferenceDefaults` (FR-047; research.md §16)
- [ ] T005 [P] Add event names `collections.git_link_create`, `collections.git_link_update`, `collections.git_link_delete`, `collections.git_link_takeover` and `git_sync.run` to server/types.ts (FR-048; data-model.md Changes to existing entities)
- [ ] T006 [P] Add `GitProviderError` (status, sanitized request, sanitized response) and `GitRateLimitedError` (retry-after seconds) to server/errors.ts for use by the provider clients and both sync tasks (research.md §9; FR-016)
- [ ] T007 [P] Create server/git/sanitize.ts: remove access tokens, URL credentials, the webhook secret and any `Authorization` text from messages, requested URLs and truncated response bodies (FR-005, FR-016, SC-011; AGENTS.md error handling rules)
- [ ] T008 Generate the migration with `yarn sequelize migration:create --name=add-git-sync-tables` and fill server/migrations/<timestamp>-add-git-sync-tables.js. Run it in one transaction. Create `git_links`, `git_synced_documents` and `git_sync_runs` with the columns in data-model.md. Indexes: partial unique on `GitLink.collectionId` where `deleted_at is null`; unique `GitLink.webhookKey`; index on `GitLink.teamId`; unique (`linkId`, `documentId`) and partial unique (`linkId`, `path`) where `deleted_at is null` on `GitSyncedDocument`, plus an index on `GitSyncedDocument.documentId`; indexes (`linkId`, `status`, `createdAt`), (`linkId`, `createdAt`) and (`createdAt`) on `GitSyncRun`. The `deleted_at` column on `git_synced_documents` is required by the partial index (see Notes)
- [ ] T009 [P] Create the GitLink model in server/models/GitLink.ts: paranoid, with `@Encrypted` on `accessToken` and `webhookSecret`. Validation: `GitLink.provider` and `GitLink.direction` are known enum values; `GitLink.repositoryUrl` is `https://` with a host and no credentials; `GitLink.branch` is non-empty and at most 255 characters; `GitLink.folder` is a relative path without `..` segments; `GitLink.webhookKey` is 43 characters. Derived values (`isPaused`, `hasAccessToken`, `openInGitUrl`) are not columns, so keep them out of the model (data-model.md Derived)
- [ ] T010 [P] Create the GitSyncedDocument model in server/models/GitSyncedDocument.ts: paranoid, with the fields in data-model.md `GitSyncedDocument`. Constraints: `GitSyncedDocument.path` is the repository path; `GitSyncedDocument.lastBlobSha` holds a 40 or 64 character blob SHA; `GitSyncedDocument.contentHash` holds a 64 character SHA-256; `GitSyncedDocument.lastChangeSource` is `outline` or `git`; `GitSyncedDocument.conflictPath`, `conflictAt`, `conflictDismissedAt` and `lastGitAuthorName` are nullable
- [ ] T011 [P] Create the GitSyncRun model in server/models/GitSyncRun.ts with the fields in data-model.md `GitSyncRun`. Constraints: `GitSyncRun.direction`, `GitSyncRun.trigger` and `GitSyncRun.status` are enums; `GitSyncRun.skipped` and `GitSyncRun.warnings` are JSONB arrays; `GitSyncRun.error` and `GitSyncRun.progress` are nullable JSONB; `GitSyncRun.createdAt` defines processing order
- [ ] T012 Register GitLink, GitSyncedDocument and GitSyncRun in server/models/index.ts with associations: GitLink to Collection (one active link), GitLink to User as owner, GitSyncedDocument to GitLink and Document, GitSyncRun to GitLink and optional Document (depends on T009, T010, T011)
- [ ] T013 [P] Create the provider interface in server/git/providers/GitProviderClient.ts with `listTree`, `getBlob`, `getHeadCommit`, `commitFiles` and `getBlobSha`, typed inputs and results, and no Outline model imports (plan.md Source Code; research.md §1)
- [ ] T014 [P] Create server/git/limits.ts with the entry-count cap, aggregate byte cap and per-file cap (the per-file cap derives from `DocumentValidation.maxStateLength`, research.md §5). Add a reader that enforces the caps while the response stream is consumed, not after buffering (AGENTS.md security rule for untrusted responses)
- [ ] T015 [P] Create server/git/providers/GitHubClient.ts implementing `GitProviderClient` over the GitHub REST API through server/utils/fetch.ts. Use `allowPrivateIPAddress: true` only for provider calls; accept `https://` hosts only; do not follow redirects to a different host; use the recursive tree with a level-by-level fallback when the tree is truncated (research.md §2, §12). Map 429 and rate-limit 403 responses to `GitRateLimitedError` (research.md §9)
- [ ] T016 [P] Create server/git/providers/GitLabClient.ts implementing `GitProviderClient` over the GitLab REST API, with commits made through the commit actions endpoint. The committer is the token user, not "Outline". This is the documented deviation in plan.md Complexity Tracking, so record it in the commit output path (see Notes)
- [ ] T017 [P] Create server/git/providers/GiteaClient.ts implementing `GitProviderClient` over the Gitea-compatible contents and tree API. This client also serves provider `other` (FR-002; research.md §1)
- [ ] T018 Create server/git/providers/createGitProviderClient.ts that returns the client for `GitLink.provider` (`github`, `gitlab`, `gitea`, `other`) (depends on T015, T016, T017)
- [ ] T019 [P] Create server/git/okfFile.ts: parse and write OKF files per contracts/okf-git-file.md §3 and §4. Parse YAML front matter with js-yaml. Title fallbacks are the first heading, then the file name, each with a warning (FR-025). Invalid YAML applies the body only with a warning. Accept only `urn:outline:document:<uuid>` for identity. Rename reserved `log.md` to `log-document.md`. Detect Git LFS pointers (`version https://git-lfs.github.com/spec/v1`). Writing reuses server/models/helpers/OKFHelper.ts
- [ ] T020 [P] Create server/git/treeDiff.ts: folder-scoped diff between two recursive trees by blob SHA (research.md §2). Keep only Markdown and the image types listed in contracts/okf-git-file.md §1. Return skipped entries with reasons for non-Markdown files, LFS pointers, submodules, `log.md` and `*.outline-conflict.md`. Return removed paths separately so they can be confirmed absent at the target commit (FR-021, FR-031)
- [ ] T021 [P] Create server/policies/gitLink.ts with cancan abilities `manage` (update on the collection, FR-012), `read` and `takeover`, and register it in server/policies/index.ts (AGENTS.md authorization rules; plan.md Constitution Check)
- [ ] T022 [P] Create zod request schemas in server/routes/api/gitLinks/schema.ts: `CollectionIdSchema`; `GitLinkWriteRequest` with `GitLink.provider`, `GitLink.repositoryUrl` (URL format, `https` only), `GitLink.branch` (1 to 255 characters), `GitLink.folder` (default `docs`, max 1024) and `GitLink.direction`; `GitLinkUpdateRequest` with `rotateWebhookSecret`; `GitSyncRunsRequest` (limit 1 to 100, default 25; offset at least 0); and the `GitLink.webhookKey` path parameter. Also create server/routes/api/gitLinks/index.ts as the route module entry

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Link a collection to a Git folder and import it (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a provider folder, tests the connection, saves, sees the webhook details, and gets a first import that creates nested documents with titles from front matter.

**Independent Test**: Link an empty collection to a test repository folder with several Markdown files that have front matter and nested folders. The collection shows the same documents, titles and nesting after the first import, the link shows the last synced commit, and a wrong token shows the HTTP status and response text with no credentials (spec.md User Story 1; FR-001 to FR-012, FR-050).

### Implementation for User Story 1

- [ ] T023 [US1] Create server/commands/gitLinkCreator.ts. Validate provider and direction. Store the redacted `GitLink.repositoryUrl`. When no token is entered, move an embedded token from the URL into `GitLink.accessToken` (FR-003, FR-004). Generate `GitLink.webhookSecret` for github, gitlab and gitea (FR-010) and a 32-byte base64url `GitLink.webhookKey`. Return 409 when the collection already has an active link (`GitLink.collectionId`, FR-006). Set the owner to the actor (FR-043). Create the link and the `collections.git_link_create` event in one transaction, then schedule the first import after commit with a non-fatal failure path (AGENTS.md database rules; research.md §15)
- [ ] T024 [US1] Create server/commands/gitLinkConnectionTester.ts. It calls `getHeadCommit` for `GitLink.branch` through createGitProviderClient and returns `{ ok, status, message, response }`. The response body is truncated and passed through server/git/sanitize.ts (FR-008, SC-007). It uses the token entered in the form or the stored token
- [ ] T025 [US1] Create server/presenters/gitLink.ts with two views. The manager view contains `id`, `collectionId`, `ownerId`, `ownerName`, `hasAccessToken` (boolean only), `webhookUrl`, `webhookSecret` (github, gitlab and gitea only) and `lastError` with request and response. The reader view contains the badge fields: provider, redacted `repositoryUrl`, `branch`, `folder`, `direction`, `lastSyncedCommit`, `lastSyncedAt`, `openInGitUrl` (via `webUrlFor`) and `paused` (FR-005, FR-013, FR-015, FR-016). The token is never presented. Uses the pause check from T076 (depends on T003, T076)
- [ ] T026 [P] [US1] Create server/presenters/gitSyncRun.ts for `GitSyncRun` fields: id, direction, trigger, status, targetCommit, filesChanged, skipped, warnings, progress, durationMs, createdAt and finishedAt. Show `error` only to managers (contracts/git-sync-api.yaml `GitSyncRun`)
- [ ] T027 [US1] Create the `gitLinks.info`, `gitLinks.create` and `gitLinks.test` handlers in server/routes/api/gitLinks/gitLinks.ts. Keep them thin: authenticate, check policy, validate with schema.ts, call the command, present. Add a rate limiter for `gitLinks.test` (T036 registers the strategy pattern; add `gitLinks.test` to it) and mount the router in server/routes/api/index.ts. Responses return null from `gitLinks.info` when the collection is not linked (contracts/git-sync-api.yaml)
- [ ] T028 [US1] Create server/queues/tasks/GitSyncInboundTask.ts extending server/queues/tasks/base/BaseTask.ts. It takes `MutexLock("git-link:<linkId>")` from server/utils/MutexLock.ts, reschedules when the lock is busy, and uses `jobId` equal to the link id. For a first import it records a `GitSyncRun` with trigger `first_import`, resolves `targetCommit` from the branch head, and processes the folder in batches with a cursor kept in `GitSyncRun.progress` so large repositories do not block other work (research.md §4, §15; Edge Cases)
- [ ] T029 [US1] Create server/commands/gitSyncInbound.ts for create and nesting. For each changed file from treeDiff, parse with okfFile and create the document with the existing `documentCreator` (server/commands/documentCreator.ts), under the link owner's authority (FR-036). The parent is the document for `<dir>/index.md`, or the collection root when there is no index (FR-026). Write one `GitSyncedDocument` per file with `lastBlobSha`, `contentHash` and `lastChangeSource` set to `git`, in one transaction per file so a retried run skips finished files (research.md §5). Add title-fallback and invalid-YAML warnings and skipped entries to the run (`GitSyncRun.warnings`, `GitSyncRun.skipped`)
- [ ] T030 [P] [US1] Create the client model in app/models/GitLink.ts with `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `webhookUrl`, `webhookSecret`, `hasAccessToken`, `lastSyncedCommit`, `lastSyncedAt`, `lastError` and `paused`, following the existing model base in app/models/base
- [ ] T031 [P] [US1] Create app/stores/GitLinksStore.ts that fetches and caches the link per collection using `CoalescedFetch` or `KeyedCoalescedFetch` (app/models/base/CoalescedFetch.ts). Forced calls during a request await a follow-up request. Add `create` and `test` actions. Keep business logic in the store (AGENTS.md MobX rules)
- [ ] T032 [US1] Create app/components/Collection/GitSyncSettings.tsx: provider select, repository URL, optional access token (never prefilled), branch, folder (default `docs`) and direction. Test connection shows status and response text. After a successful save, show the webhook URL and the secret for GitHub, GitLab and Gitea. Use styled-components, `handle*` event names, accessible labels and US English UI strings with no manually added translation keys
- [ ] T033 [US1] Add the "Git sync…" action to app/actions/definitions/collections.tsx, visible only to users with the `manage` ability and only when `GIT_SYNC_ENABLED` allows it (FR-001, FR-012)

**Checkpoint**: User Story 1 works on its own. A manager can link a folder, see the first import, and read the webhook details.

---

## Phase 4: User Story 2 - A push to the linked branch updates Outline (Priority: P1)

**Goal**: A push to the linked branch updates, adds, or archives the matching documents within seconds. Open editors see the change live. Pushes to other branches are ignored.

**Independent Test**: Push a commit that adds one file, edits one file and removes one file under the folder. The collection reflects all three within 15 seconds. A push to another branch changes nothing and is recorded as `ignored`. A request with a wrong signature is rejected with 401 (spec.md User Story 2; FR-017 to FR-024).

### Implementation for User Story 2

- [ ] T034 [US2] Create server/git/webhookVerifier.ts. Recognize the provider from its headers: GitHub (`X-GitHub-Event`, `X-Hub-Signature-256` HMAC of the raw body), GitLab (`X-Gitlab-Event`, `X-Gitlab-Token`), Gitea (`X-Gitea-Event`, `X-Gitea-Signature`, and `X-Gogs-Signature` with the same scheme). Compare with `safeEqual` from server/utils/crypto.ts. A request with no provider header is a generic trigger that carries no signature (research.md §3; FR-018, FR-019)
- [ ] T035 [US2] Change the body-parser regex for webhooks in server/routes/api/index.ts from a suffix match to `/\.webhooks(\/|$)/` so the raw body is kept for `/gitLinks.webhooks/:webhookKey` (research.md §10)
- [ ] T036 [US2] Register the webhook rate limiter in server/utils/RateLimiter.ts (and the `gitLinks.test` limiter from T027) using `RateLimiterStrategy` with `Redis.ephemeralClient` storage (FR-023; AGENTS.md performance rules)
- [ ] T037 [US2] Create server/commands/gitSyncRunReceiver.ts. Given a link and a verified request: reject with no change when `TeamPreference.GitSync` is off (FR-047). Record `ignored` for a push to a branch other than `GitLink.branch` (FR-020). Record `paused` when the owner is inactive (uses T076). Otherwise create a `GitSyncRun` with `status` `queued`, `trigger` `provider_push` or `generic_hook`, `providerDeliveryId` and informational `beforeCommit`. For generic requests the payload is only a trigger and its file list is ignored (FR-019). Schedule `GitSyncInboundTask` with `jobId` equal to the link id after commit, non-fatally (research.md §4)
- [ ] T038 [US2] Add the public `gitLinks.webhooks/:webhookKey` handler in server/routes/api/gitLinks/gitLinks.ts. Apply the rate limiter. Return 202 with `runId` and `status`, 401 for a failing signature or token, 404 for an unknown key, and 429 when limited. Nothing changes on any failure (contracts/git-sync-api.yaml)
- [ ] T039 [US2] Implement the ordered apply loop in server/queues/tasks/GitSyncInboundTask.ts: load queued runs for the link ordered by (`createdAt`, `id`) and move each one through `running` to `succeeded`, `failed` or `waiting`, one at a time (FR-022; data-model.md GitSyncRun state transitions). On a rate-limit error, set `waiting` with exponential backoff starting at 30 seconds and capped at 30 minutes (research.md §9)
- [ ] T040 [US2] In server/commands/gitSyncInbound.ts, resolve the target commit that the run points to and never assume the previous commit still exists. When the provider returns 404 for the commit, record `failed` with a sanitized error and change no documents (FR-024; Edge Cases force push and unknown commit). Fall back to stored `lastBlobSha` values when `lastSyncedCommit` is gone (research.md §2)
- [ ] T041 [US2] Extend server/commands/gitSyncInbound.ts for updates and removals. Changed files of an existing synced document are applied with `documentUpdater` (server/commands/documentUpdater.ts), which creates new revisions (FR-033). A removed path is archived with the existing archive path only after it is confirmed absent at the target commit (FR-021). A generic request that lists a file as removed while it exists at the target does not archive it (Edge Cases)
- [ ] T042 [US2] In server/commands/gitSyncInbound.ts, call `APIUpdateExtension.notifyUpdate` (server/collaboration/APIUpdateExtension.ts) after each applied document so open editors update without reload (FR-032). Store the applied `contentHash` so the resulting document events are dropped by outbound sync (research.md §6)

**Checkpoint**: User Stories 1 and 2 both work. Pushes update Outline, and invalid or ignored pushes change nothing.

---

## Phase 5: User Story 3 - An edit in Outline reaches Git (Priority: P1)

**Goal**: Publishing, editing, moving, archiving or deleting a document in a two-way link results in one commit per document per 60 seconds on the linked branch. Read-only links make no commits.

**Independent Test**: In a two-way link, publish a new document and edit an existing one. Confirm one commit per document appears within 60 seconds of the last edit, the committed file has the title, body and `resource` identifier, and the commit author is the Outline editor with committer `Outline` (spec.md User Story 3; FR-037 to FR-042).

### Implementation for User Story 3

- [ ] T043 [US3] Create server/commands/gitSyncOutbound.ts. Render the document with `DocumentHelper.toMarkdown` (server/models/helpers/DocumentHelper.tsx) and write front matter with `type`, `title`, `resource` (`urn:outline:document:<uuid>`, set on first commit, FR-039) and `status` (contracts/okf-git-file.md §3). Skip the commit when the rendered content hash equals `GitSyncedDocument.contentHash` (echo prevention, research.md §6). Commit the single file with author set to the Outline editor's name and email and committer `Outline` (FR-038, GitHub and Gitea). Use the commit messages in contracts/okf-git-file.md §5. Refuse with a `paused` run when the owner is inactive (uses T076), and make no commit for `git_only` links (FR-042; research.md §8)
- [ ] T044 [US3] In server/commands/gitSyncOutbound.ts, handle moves, archive, unarchive, restore and delete. A move writes the new path and removes the old one in the same commit (FR-040). Archive or delete removes the file, and unarchive or restore writes it again (contracts/okf-git-file.md §5)
- [ ] T045 [US3] In server/commands/gitSyncOutbound.ts, write image and attachment references as the instance's stable attachment redirects using `signedUrlToAttachmentUrl`, so no expiring signed URL is committed. Images are not committed in v1 (research.md §17; AGENTS.md editor rules)
- [ ] T046 [US3] Create server/queues/tasks/GitSyncOutboundTask.ts extending server/queues/tasks/base/BaseTask.ts. Use `jobId` equal to the document id and a delay of `max(0, lastCommittedAt + 60 s − now)` (FR-037; research.md §6). Take `MutexLock("git-link:<linkId>")` shared with the inbound task and reschedule when it is busy. Record a `GitSyncRun` with direction `outbound`, trigger `document_change` and the `documentId`
- [ ] T047 [P] [US3] Create server/queues/processors/GitSyncDocumentProcessor.ts that listens to `documents.publish`, `documents.update`, `documents.move`, `documents.archive`, `documents.unarchive`, `documents.restore` and `documents.delete`. For documents in a linked collection with direction `two_way`, it schedules `GitSyncOutboundTask` non-fatally. Register it in server/queues/processors/index.ts
- [ ] T048 [P] [US3] Update server/policies/document.ts so `update` is denied when the collection's `GitLink.direction` is `git_only`, making those documents read-only in Outline (FR-042; research.md §14)
- [ ] T049 [P] [US3] Update server/collaboration/AuthenticationExtension.ts to reject collaborative edit connections for documents in `git_only` links (FR-042; research.md §14)
- [ ] T050 [US3] Create server/commands/gitLinkSyncState.ts, which updates `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt` and clears `GitLink.lastError` after a successful run, and sets `lastError` with a sanitized request and response after a failure (FR-016; data-model.md `GitLink.lastSyncedCommit`, `GitLink.lastError`). Call it from gitSyncOutbound.ts here and from gitSyncInbound.ts in User Story 2

**Checkpoint**: Outbound sync works. Edits in two-way links reach Git within the 60-second bound, and git_only documents are read-only.

---

## Phase 6: User Story 4 - Changes keep the right author and history (Priority: P2)

**Goal**: Git changes are attributed to the matching active workspace member when the commit email matches. Otherwise they are attributed to the link owner, labelled "via Git" with the commit author's name.

**Independent Test**: Push one commit from an email that matches a workspace member and one from an unknown email. The first appears as that member's revision. The second appears as "via Git" with the author's name (spec.md User Story 4; FR-034 to FR-036, SC-005).

### Implementation for User Story 4

- [ ] T051 [P] [US4] Add optional `via?: "git"`, `gitAuthorName?: string` and `gitCommit?: string` to the `SourceMetadata` type used by `Revision.sourceMetadata` in server/models/Revision.ts (data-model.md Changes to existing entities; FR-035, FR-048)
- [ ] T052 [P] [US4] Create server/commands/gitSyncAttribution.ts. Match the commit author email to `User.email` case-insensitively and exactly for active members only (suspended members never match, FR-034). Otherwise return `{ via: "git", gitAuthorName }` with the link owner as actor (FR-035). The owner stays the authority for every write (FR-036)
- [ ] T053 [US4] Pass the attribution from T052 through server/commands/gitSyncInbound.ts into `documentCreator` and `documentUpdater`, so revision `createdById`, "last edited by", activity and notifications name the matched member (FR-049). Set `GitSyncedDocument.lastGitAuthorName` for unmatched authors and store `gitCommit` in `Revision.sourceMetadata` (data-model.md `Revision.sourceMetadata`)
- [ ] T054 [P] [US4] Add `lastEditedVia` (`{ type: "git", authorName }` when `GitSyncedDocument.lastChangeSource` is `git` and the author is unmatched) to the document presenter in server/presenters/document.ts (data-model.md Document presenter fields)
- [ ] T055 [P] [US4] Show a "via Git" label with the commit author's name in the existing "last edited by" display and revision history components. Locate them with a search for `lastEditedBy` under app/components and app/scenes

**Checkpoint**: Git-made changes are attributed correctly, and Outline edits are attributed as before.

---

## Phase 7: User Story 5 - Renames and moves in Git keep document identity (Priority: P2)

**Goal**: A file that keeps its `resource` identifier and is renamed or moved in Git updates the same document, which keeps its comments, stars and inbound links.

**Independent Test**: Create a document with a comment and a star, let it commit to Git, rename and move the file in Git, and confirm the same document now sits at the new location (spec.md User Story 5; FR-027, FR-028, SC-004).

### Implementation for User Story 5

- [ ] T056 [US5] Implement identity resolution in server/commands/gitSyncInbound.ts in this order (contracts/okf-git-file.md §4): a `resource` URN matching an active `GitSyncedDocument` of the link updates and moves that document; a URN matching a document in the collection without a row adopts it; no valid URN with a document at the same path updates it; otherwise create. A second file that claims the same URN is treated as new with a warning (FR-027, FR-028; Edge Cases). Cite `data-model.md` `GitSyncedDocument.documentId` and `GitSyncedDocument.path` for the uniqueness rules
- [ ] T057 [US5] In server/commands/gitSyncInbound.ts, move matched documents with the existing `documentMover` (server/commands/documentMover.ts) when the path or parent folder changes, keeping the document ID so comments, stars and inbound links stay (FR-027; SC-004). Update `GitSyncedDocument.path` in the same transaction
- [ ] T058 [US5] In server/commands/gitSyncOutbound.ts, make a document that was adopted by path write its `resource` URN on its next Outline commit (contracts/okf-git-file.md §4 rule 3; FR-029)

**Checkpoint**: Renames and moves in Git keep document identity.

---

## Phase 8: User Story 6 - Conflicts keep both versions (Priority: P2)

**Goal**: When the file changed in Git since the last sync and the document has a pending Outline edit, the Git file is preserved and the Outline version is committed beside it as `<name>.outline-conflict.md`. The document shows a conflict notice until a manager dismisses it.

**Independent Test**: Edit a file in Git and the same document in Outline before the next outbound commit. The repository gains `<name>.outline-conflict.md`, the original file keeps the Git version, and the document shows a conflict notice (spec.md User Story 6; FR-041, SC-008).

### Implementation for User Story 6

- [ ] T059 [US6] In server/commands/gitSyncOutbound.ts, compare the remote blob SHA with `GitSyncedDocument.lastBlobSha`. On a mismatch, leave the original file untouched, commit the Outline version as `<name>.outline-conflict.md` beside it with message `Outline: <title>`, and set `GitSyncedDocument.conflictPath` and `conflictAt` (FR-041; SC-008; plan.md key decision 6)
- [ ] T060 [US6] In server/commands/gitSyncInbound.ts, list conflict copies (`*.outline-conflict.md`) in the run's `skipped` entries with reason `conflict copy`, so they never become documents (contracts/okf-git-file.md §1; quickstart.md Scenario F step 4)
- [ ] T061 [P] [US6] Create server/commands/gitSyncConflictDismisser.ts. A manager dismisses the notice by setting `GitSyncedDocument.conflictDismissedAt`. The conflict file stays in the repository (FR-041; spec.md User Story 6 scenario 2)
- [ ] T062 [US6] Add the `documents.dismissGitConflict` handler in server/routes/api/documents/documents.ts. Require the `manage` ability on the collection. Load the document from the request and use its canonical UUID for all later queries and writes, including when the request sends a slug (AGENTS.md API rules). Use T061 to dismiss
- [ ] T063 [US6] Add the open conflict notice (`conflictPath`, `conflictAt`, only while `conflictDismissedAt` is null) to the document presenter in server/presenters/document.ts. Show it only to users who can manage the collection. This file is also edited in T054, so run after it
- [ ] T064 [P] [US6] Render the conflict notice with the existing app/components/Notice.tsx in the document header, with a dismiss action that calls `documents.dismissGitConflict`. Use `handle*` names and accessible labels

**Checkpoint**: Conflicts keep both versions and the notice can be dismissed.

---

## Phase 9: User Story 7 - Readers see where the content comes from (Priority: P2)

**Goal**: Anyone who can read a linked collection, including public share visitors, sees a "Synced with Git" badge with the repository URL without credentials, branch, last synced commit, time and an "Open in Git" link. Signed-in readers see the sync panel. Managers see request and response details for errors.

**Independent Test**: Open a linked collection and its public share as a visitor and as a manager. The badge is visible to both, the sync panel is hidden from the visitor, and the manager sees the request and response of the last error (spec.md User Story 7; FR-013 to FR-016, SC-011).

### Implementation for User Story 7

- [ ] T065 [US7] Add the `gitLinks.runs` handler in server/routes/api/gitLinks/gitLinks.ts: paginated, newest first, for signed-in users who can read the collection, presented with server/presenters/gitSyncRun.ts (FR-015; contracts/git-sync-api.yaml)
- [ ] T066 [US7] Add the `gitSync` public badge summary and the signed-in `gitLink` manager view to server/presenters/collection.ts. The public share presentation (used by `shares.info` in server/routes/api/shares/shares.ts) gets only the reader view, with no webhook URL, sync panel data or error details (FR-014, FR-015; research.md §13)
- [ ] T067 [P] [US7] Create app/components/Collection/GitSyncBadge.tsx: "Synced with Git" with the redacted repository URL, branch, last synced commit and its time, and an "Open in Git" link. Visible to everyone who can read the collection. Accessible per the existing header badge standards (FR-013, FR-014)
- [ ] T068 [P] [US7] Mount GitSyncBadge in the collection header in app/scenes/Collection/components/Header.tsx, reading the link only from the collection's data (FR-013)
- [ ] T069 [P] [US7] Create app/components/Collection/GitSyncPanel.tsx: recent runs with pagination, the webhook URL and secret for signed-in readers, the owner, progress of a running first import (FR-050), and the last error with request and response for managers only. Hidden from public share visitors (FR-015, FR-016)
- [ ] T070 [US7] Open GitSyncPanel from the "Git sync…" action in app/actions/definitions/collections.tsx. This file is also edited in T033, so run after it

**Checkpoint**: Readers see the badge, and only signed-in readers see the panel and webhook details.

---

## Phase 10: User Story 8 - Ownership, takeover and offboarding (Priority: P3)

**Goal**: Managers can change branch, folder, direction and token, unlink, and take over the link. When the owner is suspended or removed, the link pauses, managers are notified, and a takeover resumes syncing and applies the pending pushes in order.

**Independent Test**: Suspend the link owner and confirm no change is applied under their name and that managers are notified. Take over as a different manager and confirm syncing resumes (spec.md User Story 8; FR-043 to FR-047, SC-009).

### Implementation for User Story 8

- [ ] T071 [P] [US8] Create server/commands/gitLinkUpdater.ts: change `GitLink.branch`, `folder`, `direction`, `accessToken` (null leaves it unchanged) and rotate `webhookSecret` when `rotateWebhookSecret` is true. Changes apply to later runs. Record `collections.git_link_update` (FR-011; data-model.md `GitLink.branch`, `GitLink.folder`, `GitLink.direction`)
- [ ] T072 [P] [US8] Create server/commands/gitLinkDeleter.ts for unlinking. Soft-delete the `GitLink`, drop pending debounced outbound jobs for its documents, and record `collections.git_link_delete`. Documents stay in the collection (FR-011; Edge Cases; data-model.md Retention)
- [ ] T073 [US8] Add the `gitLinks.update` and `gitLinks.delete` handlers in server/routes/api/gitLinks/gitLinks.ts, thin, using schema.ts and T071 and T072
- [ ] T074 [P] [US8] Create server/commands/gitLinkTakeover.ts: check the `takeover` ability, set `GitLink.ownerId` to the actor, resume paused runs, schedule `GitSyncInboundTask` so queued and paused runs apply in order, and record `collections.git_link_takeover` (FR-045; research.md §8)
- [ ] T075 [US8] Add the `gitLinks.takeover` handler in server/routes/api/gitLinks/gitLinks.ts, using T074
- [ ] T076 [P] [US8] Create server/commands/gitLinkPauseChecker.ts exporting a function that computes whether a link is paused: the owner is suspended, deleted, or no longer an active team member. It is computed when a run is processed, not stored (data-model.md Derived `isPaused`; research.md §8; FR-044). Used by T025, T037 and T043
- [ ] T077 [US8] Create server/queues/processors/GitSyncOwnerProcessor.ts that listens to `users.suspend` and `users.delete`. It notifies managers of the owner's linked collections through the existing notification model (server/models/Notification.ts) and processor pattern in server/queues/processors/UserSuspendedProcessor.ts (FR-044). If an email is sent, follow the AGENTS.md subscription `beforeSend` rule. Register it in server/queues/processors/index.ts
- [ ] T078 [P] [US8] Add the workspace Git sync toggle to the existing preferences scene under app/scenes/Settings/, bound to `TeamPreference.GitSync`, visible only to admins (FR-047)
- [ ] T079 [US8] Enforce the workspace switch in server/queues/tasks/GitSyncInboundTask.ts and server/queues/tasks/GitSyncOutboundTask.ts. When `TeamPreference.GitSync` is off, the run records `disabled` and does nothing. Links and their settings are kept (FR-047; data-model.md `GitSyncRun.status`)
- [ ] T080 [US8] Verify that suspended users' API keys and connected apps cannot change linked content, and add a check in server/policies/document.ts only if the existing suspension checks do not already cover them (FR-046)
- [ ] T081 [US8] Add takeover, update and unlink controls for managers to app/components/Collection/GitSyncSettings.tsx, hidden from users without the `manage` ability (FR-011, FR-012). This file is also edited in T032, so run after it

**Checkpoint**: Ownership changes, pause and takeover, and the workspace switch all work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, sanitization audit, documentation of public APIs, release gates and validation

- [ ] T082 Create server/queues/tasks/CleanupOldGitSyncRunsTask.ts as a daily cron task (follow the pattern in server/queues/tasks/CleanupDeletedTeamsTask.ts). It deletes `GitSyncRun` rows older than 90 days and hard-deletes `GitSyncedDocument` rows of soft-deleted `GitLink` rows (data-model.md Retention; plan.md Scale/Scope)
- [ ] T083 [P] Audit every sync log line, run record and error path in server/git/, server/commands/gitSync*.ts, server/commands/gitLink*.ts and server/queues/tasks/GitSync*.ts. Every error and log must pass through server/git/sanitize.ts, and error-report extras must be sanitized as a whole object (FR-005, FR-016, SC-011; AGENTS.md log sanitization rule)
- [ ] T084 [P] Add JSDoc (description, `@param` and `@return` in lowercase with final periods, `@throws` where applicable) to all exported functions and classes in server/git/, server/commands/gitSync*.ts, server/commands/gitLink*.ts and shared/utils/gitRepositoryUrl.ts (AGENTS.md documentation rules)
- [ ] T085 Release gate: complete the security review of the provider calls that use `allowPrivateIPAddress` in server/git/providers/*.ts (plan.md Complexity Tracking; spec.md Assumptions). Record the review outcome in plan.md under Complexity Tracking
- [ ] T086 Measure the first import of a 500-file folder against SC-006 (under 5 minutes) and check that the batching in T028 keeps other workspace tasks unblocked. Record the timing in the first import's sync run and in specs/001-git-collection-sync/plan.md
- [ ] T087 Run the validation steps in specs/001-git-collection-sync/quickstart.md for Scenarios A to H, including the design-partner beta flag, and record the outcome for each scenario in that file
- [ ] T088 Run `yarn lint`, `yarn format` and `yarn tsc` on the changed files and fix any issues (AGENTS.md code quality rules)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational.
  - US1 and US2 are P1. US2 needs US1's first import path (T028, T029) for its apply loop.
  - US3 needs US1's document writes and the shared mutex from T028.
  - US4 to US6 build on the inbound and outbound commands from US1 to US3.
  - US7 and US8 depend on the presenters and routes from US1.
- **Polish (Phase 11)**: Depends on the user stories that are in scope.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. Required for the MVP.
- **User Story 2 (P1)**: Starts after US1 (shares `gitSyncInbound.ts` and `GitSyncInboundTask.ts`).
- **User Story 3 (P1)**: Starts after US1 (shares the mutex and `GitLink` state). Independent of US2 for outbound logic.
- **User Story 4 (P2)**: Starts after US2 (attribution is wired into inbound writes).
- **User Story 5 (P2)**: Starts after US2 (identity resolution is in inbound) and US3 (outbound URN writes).
- **User Story 6 (P2)**: Starts after US3 (conflict detection is in outbound).
- **User Story 7 (P2)**: Starts after US1 (presenters and routes). Badge and panel are independent of US2 to US6.
- **User Story 8 (P3)**: Starts after US1 and US2 (takeover resumes queued runs).

### Within Each User Story

- Commands before tasks and processors.
- Tasks and processors before routes.
- Routes and presenters before client components.
- Files edited by more than one task run in order, not in parallel (for example `gitSyncInbound.ts`, `gitSyncOutbound.ts`, `gitLinks.ts`, `GitSyncSettings.tsx`).

### Parallel Opportunities

- Setup: T002 runs alongside T001.
- Foundational: T003, T005, T006, T007, T009, T010, T011, T013, T014, T015, T016, T017, T019, T020, T021 and T022 touch different files and can run in parallel. T008 and T012 are sequential.
- US1: T026, T030 and T031 are parallel. T032 follows T031.
- US2: Sequential in `gitSyncInbound.ts` and `GitSyncInboundTask.ts`.
- US3: T047, T048 and T049 are parallel.
- US4: T051, T052, T054 and T055 are parallel.
- US6: T061 and T064 are parallel.
- US7: T067, T068 and T069 are parallel.
- US8: T071, T072, T074, T076 and T078 are parallel.
- Polish: T083 and T084 are parallel.

---

## Parallel Example: Foundational models and engine

```bash
# Launch these independent Foundational tasks together:
Task: "Create the GitLink model in server/models/GitLink.ts" (T009)
Task: "Create the GitSyncedDocument model in server/models/GitSyncedDocument.ts" (T010)
Task: "Create the GitSyncRun model in server/models/GitSyncRun.ts" (T011)
Task: "Create the provider interface in server/git/providers/GitProviderClient.ts" (T013)
Task: "Create server/git/limits.ts" (T014)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Link a test repository folder, confirm the first import, and confirm a wrong token shows status and response text with no credentials (quickstart.md Scenario A).
5. Demo or deploy only if this slice is ready.

### Incremental Delivery

1. Setup + Foundational: foundation ready.
2. US1: link and first import (MVP).
3. US2: inbound push sync (P1 core promise).
4. US3: outbound edits (completes the two-way loop).
5. US4 to US6: authorship, identity and conflicts (P2).
6. US7: badge and panel (P2).
7. US8: ownership, takeover and workspace switch (P3).
8. Polish: retention, sanitization, release gates and validation.

---

## Notes

- **Tests omitted**: spec.md does not request tests and no TDD approach was requested, so no test tasks were generated. AGENTS.md requires colocated Vitest files for business logic, and quickstart.md lists test files that do not yet exist. If the owner wants them, add a test task before each implementation task listed above.
- **`GitSyncedDocument.deletedAt`**: data-model.md defines the partial unique index on (`linkId`, `path`) "where the row is active (`deletedAt is null`)", but the column list has no `deletedAt`. T008 and T010 add it, and the model is paranoid. Update data-model.md to match.
- **GitLab committer (open deviation)**: FR-038 requires committer `Outline`, but the GitLab commit API uses the token user as committer (plan.md Complexity Tracking). T016 implements the documented fallback. This needs a spec decision before release.
- **Webhook key length**: data-model.md fixes `GitLink.webhookKey` at 43 characters. The API contract's path parameter says `minLength: 20`. T022 follows data-model.md, which satisfies the contract.
- **Private-network calls**: T015 to T017 use `allowPrivateIPAddress`. This is a release gate (T085).
- **Extension hooks**: `.specify/extensions.yml` does not exist, so no `before_tasks` or `after_tasks` hooks were registered or run.
- **Repository rules**: no new Markdown files are created in the repository. Spec Kit documents under `specs/` are exempt as the user instructed.
