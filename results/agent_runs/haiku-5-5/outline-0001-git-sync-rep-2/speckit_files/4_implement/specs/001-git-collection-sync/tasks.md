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

- [X] T001 Create shared Git sync enums in shared/types/gitSync.ts: `GitProvider` (github, gitlab, gitea, other), `GitLinkDirection` (two_way, git_only), `GitSyncDirection` (inbound, outbound), `GitSyncTrigger` (provider_push, generic_hook, first_import, takeover_resume, manual_test, document_change), `GitSyncRunStatus` (queued, running, succeeded, failed, ignored, paused, waiting, disabled) and `GitSyncLastChangeSource` (outline, git). Values must match `data-model.md` `GitLink.provider`, `GitLink.direction`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.status` and `GitSyncedDocument.lastChangeSource`
- [X] T002 [P] Add the `GIT_SYNC_ENABLED` environment setting (default `true`) in server/env.ts using the existing boolean env pattern, as the deployment-level switch in research.md §16

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, provider-neutral engine, policies and route schemas that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Create shared URL helpers in shared/utils/gitRepositoryUrl.ts: `redactRepositoryUrl(url)` that removes user-information, and `webUrlFor(provider, repositoryUrl, branch, folder)` that builds the "Open in Git" URL. Used by server and app (FR-005, FR-013; plan.md Source Code)
- [X] T004 Add `GitSync = "gitSync"` to `TeamPreference` in shared/types/team.ts and set its default to `true` in `TeamPreferenceDefaults` (FR-047; research.md §16)
- [X] T005 [P] Add event names `collections.git_link_create`, `collections.git_link_update`, `collections.git_link_delete`, `collections.git_link_takeover` and `git_sync.run` to server/types.ts (FR-048; data-model.md Changes to existing entities)
- [X] T006 [P] Add `GitProviderError` (status, sanitized request, sanitized response) and `GitRateLimitedError` (retry-after seconds) to server/errors.ts for use by the provider clients and both sync tasks (research.md §9; FR-016)
- [X] T007 [P] Create server/git/sanitize.ts: remove access tokens, URL credentials, the webhook secret and any `Authorization` text from messages, requested URLs and truncated response bodies (FR-005, FR-016, SC-011; AGENTS.md error handling rules)
- [X] T008 Generate the migration with `yarn sequelize migration:create --name=add-git-sync-tables` and fill server/migrations/<timestamp>-add-git-sync-tables.js. Run it in one transaction. Create `git_links`, `git_synced_documents` and `git_sync_runs` with the columns in data-model.md. Indexes: partial unique on `GitLink.collectionId` where `deleted_at is null`; unique `GitLink.webhookKey`; index on `GitLink.teamId`; unique (`linkId`, `documentId`) and partial unique (`linkId`, `path`) where `deleted_at is null` on `GitSyncedDocument`, plus an index on `GitSyncedDocument.documentId`; indexes (`linkId`, `status`, `createdAt`), (`linkId`, `createdAt`) and (`createdAt`) on `GitSyncRun`. The `deleted_at` column on `git_synced_documents` is required by the partial index (see Notes)
- [X] T009 [P] Create the GitLink model in server/models/GitLink.ts: paranoid, with `@Encrypted` on `accessToken` and `webhookSecret`. Validation: `GitLink.provider` and `GitLink.direction` are known enum values; `GitLink.repositoryUrl` is `https://` with a host and no credentials; `GitLink.branch` is non-empty and at most 255 characters; `GitLink.folder` is a relative path without `..` segments; `GitLink.webhookKey` is 43 characters. Derived values (`isPaused`, `hasAccessToken`, `openInGitUrl`) are not columns, so keep them out of the model (data-model.md Derived)
- [X] T010 [P] Create the GitSyncedDocument model in server/models/GitSyncedDocument.ts: paranoid, with the fields in data-model.md `GitSyncedDocument`. Constraints: `GitSyncedDocument.path` is the repository path; `GitSyncedDocument.lastBlobSha` holds a 40 or 64 character blob SHA; `GitSyncedDocument.contentHash` holds a 64 character SHA-256; `GitSyncedDocument.lastChangeSource` is `outline` or `git`; `GitSyncedDocument.conflictPath`, `conflictAt`, `conflictDismissedAt` and `lastGitAuthorName` are nullable
- [X] T011 [P] Create the GitSyncRun model in server/models/GitSyncRun.ts with the fields in data-model.md `GitSyncRun`. Constraints: `GitSyncRun.direction`, `GitSyncRun.trigger` and `GitSyncRun.status` are enums; `GitSyncRun.skipped` and `GitSyncRun.warnings` are JSONB arrays; `GitSyncRun.error` and `GitSyncRun.progress` are nullable JSONB; `GitSyncRun.createdAt` defines processing order
- [X] T012 Register GitLink, GitSyncedDocument and GitSyncRun in server/models/index.ts with associations: GitLink to Collection (one active link), GitLink to User as owner, GitSyncedDocument to GitLink and Document, GitSyncRun to GitLink and optional Document (depends on T009, T010, T011)
- [X] T013 [P] Create the provider interface in server/git/providers/GitProviderClient.ts with `listTree`, `getBlob`, `getHeadCommit`, `commitFiles` and `getBlobSha`, typed inputs and results, and no Outline model imports (plan.md Source Code; research.md §1)
- [X] T014 [P] Create server/git/limits.ts with the entry-count cap, aggregate byte cap and per-file cap (the per-file cap derives from `DocumentValidation.maxStateLength`, research.md §5). Add a reader that enforces the caps while the response stream is consumed, not after buffering (AGENTS.md security rule for untrusted responses)
- [X] T015 [P] Create server/git/providers/GitHubClient.ts implementing `GitProviderClient` over the GitHub REST API through server/utils/fetch.ts. Use `allowPrivateIPAddress: true` only for provider calls; accept `https://` hosts only; do not follow redirects to a different host; use the recursive tree with a level-by-level fallback when the tree is truncated (research.md §2, §12). Map 429 and rate-limit 403 responses to `GitRateLimitedError` (research.md §9)
- [X] T016 [P] Create server/git/providers/GitLabClient.ts implementing `GitProviderClient` over the GitLab REST API, with commits made through the commit actions endpoint. The committer is the token user, not "Outline". This is the documented deviation in plan.md Complexity Tracking, so record it in the commit output path (see Notes)
- [X] T017 [P] Create server/git/providers/GiteaClient.ts implementing `GitProviderClient` over the Gitea-compatible contents and tree API. This client also serves provider `other` (FR-002; research.md §1)
- [X] T018 Create server/git/providers/createGitProviderClient.ts that returns the client for `GitLink.provider` (`github`, `gitlab`, `gitea`, `other`) (depends on T015, T016, T017)
- [X] T019 [P] Create server/git/okfFile.ts: parse and write OKF files per contracts/okf-git-file.md §3 and §4. Parse YAML front matter with js-yaml. Title fallbacks are the first heading, then the file name, each with a warning (FR-025). Invalid YAML applies the body only with a warning. Accept only `urn:outline:document:<uuid>` for identity. Rename reserved `log.md` to `log-document.md`. Detect Git LFS pointers (`version https://git-lfs.github.com/spec/v1`). Writing reuses server/models/helpers/OKFHelper.ts
- [X] T020 [P] Create server/git/treeDiff.ts: folder-scoped diff between two recursive trees by blob SHA (research.md §2). Keep only Markdown and the image types listed in contracts/okf-git-file.md §1. Return skipped entries with reasons for non-Markdown files, LFS pointers, submodules, `log.md` and `*.outline-conflict.md`. Return removed paths separately so they can be confirmed absent at the target commit (FR-021, FR-031)
- [X] T021 [P] Create server/policies/gitLink.ts with cancan abilities `manage` (update on the collection, FR-012), `read` and `takeover`, and register it in server/policies/index.ts (AGENTS.md authorization rules; plan.md Constitution Check)
- [X] T022 [P] Create zod request schemas in server/routes/api/gitLinks/schema.ts: `CollectionIdSchema`; `GitLinkWriteRequest` with `GitLink.provider`, `GitLink.repositoryUrl` (URL format, `https` only), `GitLink.branch` (1 to 255 characters), `GitLink.folder` (default `docs`, max 1024) and `GitLink.direction`; `GitLinkUpdateRequest` with `rotateWebhookSecret`; `GitSyncRunsRequest` (limit 1 to 100, default 25; offset at least 0); and the `GitLink.webhookKey` path parameter. Also create server/routes/api/gitLinks/index.ts as the route module entry

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Link a collection to a Git folder and import it (Priority: P1) 🎯 MVP

**Goal**: A collection manager links a collection to a provider folder, tests the connection, saves, sees the webhook details, and gets a first import that creates nested documents with titles from front matter.

**Independent Test**: Link an empty collection to a test repository folder with several Markdown files that have front matter and nested folders. The collection shows the same documents, titles and nesting after the first import, the link shows the last synced commit, and a wrong token shows the HTTP status and response text with no credentials (spec.md User Story 1; FR-001 to FR-012, FR-050).

### Implementation for User Story 1

- [X] T023 [US1] Create server/commands/gitLinkCreator.ts. Validate provider and direction. Store the redacted `GitLink.repositoryUrl`. When no token is entered, move an embedded token from the URL into `GitLink.accessToken` (FR-003, FR-004). Generate `GitLink.webhookSecret` for github, gitlab and gitea (FR-010) and a 32-byte base64url `GitLink.webhookKey`. Return 409 when the collection already has an active link (`GitLink.collectionId`, FR-006). Set the owner to the actor (FR-043). Create the link and the `collections.git_link_create` event in one transaction, then schedule the first import after commit with a non-fatal failure path (AGENTS.md database rules; research.md §15)
- [X] T024 [US1] Create server/commands/gitLinkConnectionTester.ts. It calls `getHeadCommit` for `GitLink.branch` through createGitProviderClient and returns `{ ok, status, message, response }`. The response body is truncated and passed through server/git/sanitize.ts (FR-008, SC-007). It uses the token entered in the form or the stored token
- [X] T025 [US1] Create server/presenters/gitLink.ts with two views. The manager view contains `id`, `collectionId`, `ownerId`, `ownerName`, `hasAccessToken` (boolean only), `webhookUrl`, `webhookSecret` (github, gitlab and gitea only) and `lastError` with request and response. The reader view contains the badge fields: provider, redacted `repositoryUrl`, `branch`, `folder`, `direction`, `lastSyncedCommit`, `lastSyncedAt`, `openInGitUrl` (via `webUrlFor`) and `paused` (FR-005, FR-013, FR-015, FR-016). The token is never presented. Uses the pause check from T076 (depends on T003, T076)
- [X] T026 [P] [US1] Create server/presenters/gitSyncRun.ts for `GitSyncRun` fields: id, direction, trigger, status, targetCommit, filesChanged, skipped, warnings, progress, durationMs, createdAt and finishedAt. Show `error` only to managers (contracts/git-sync-api.yaml `GitSyncRun`)
- [X] T027 [US1] Create the `gitLinks.info`, `gitLinks.create` and `gitLinks.test` handlers in server/routes/api/gitLinks/gitLinks.ts. Keep them thin: authenticate, check policy, validate with schema.ts, call the command, present. Add a rate limiter for `gitLinks.test` (T036 registers the strategy pattern; add `gitLinks.test` to it) and mount the router in server/routes/api/index.ts. Responses return null from `gitLinks.info` when the collection is not linked (contracts/git-sync-api.yaml)
- [X] T028 [US1] Create server/queues/tasks/GitSyncInboundTask.ts extending server/queues/tasks/base/BaseTask.ts. It takes `MutexLock("git-link:<linkId>")` from server/utils/MutexLock.ts, reschedules when the lock is busy, and uses `jobId` equal to the link id. For a first import it records a `GitSyncRun` with trigger `first_import`, resolves `targetCommit` from the branch head, and processes the folder in batches with a cursor kept in `GitSyncRun.progress` so large repositories do not block other work (research.md §4, §15; Edge Cases)
- [X] T029 [US1] Create server/commands/gitSyncInbound.ts for create and nesting. For each changed file from treeDiff, parse with okfFile and create the document with the existing `documentCreator` (server/commands/documentCreator.ts), under the link owner's authority (FR-036). The parent is the document for `<dir>/index.md`, or the collection root when there is no index (FR-026). Write one `GitSyncedDocument` per file with `lastBlobSha`, `contentHash` and `lastChangeSource` set to `git`, in one transaction per file so a retried run skips finished files (research.md §5). Add title-fallback and invalid-YAML warnings and skipped entries to the run (`GitSyncRun.warnings`, `GitSyncRun.skipped`)
- [X] T030 [P] [US1] Create the client model in app/models/GitLink.ts with `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `webhookUrl`, `webhookSecret`, `hasAccessToken`, `lastSyncedCommit`, `lastSyncedAt`, `lastError` and `paused`, following the existing model base in app/models/base
- [X] T031 [P] [US1] Create app/stores/GitLinksStore.ts that fetches and caches the link per collection using `CoalescedFetch` or `KeyedCoalescedFetch` (app/models/base/CoalescedFetch.ts). Forced calls during a request await a follow-up request. Add `create` and `test` actions. Keep business logic in the store (AGENTS.md MobX rules)
- [X] T032 [US1] Create app/components/Collection/GitSyncSettings.tsx: provider select, repository URL, optional access token (never prefilled), branch, folder (default `docs`) and direction. Test connection shows status and response text. After a successful save, show the webhook URL and the secret for GitHub, GitLab and Gitea. Use styled-components, `handle*` event names, accessible labels and US English UI strings with no manually added translation keys
- [X] T033 [US1] Add the "Git sync…" action to app/actions/definitions/collections.tsx, visible only to users with the `manage` ability and only when `GIT_SYNC_ENABLED` allows it (FR-001, FR-012)

**Checkpoint**: User Story 1 works on its own. A manager can link a folder, see the first import, and read the webhook details.

---

## Phase 4: User Story 2 - A push to the linked branch updates Outline (Priority: P1)

**Goal**: A push to the linked branch updates, adds, or archives the matching documents within seconds. Open editors see the change live. Pushes to other branches are ignored.

**Independent Test**: Push a commit that adds one file, edits one file and removes one file under the folder. The collection reflects all three within 15 seconds. A push to another branch changes nothing and is recorded as `ignored`. A request with a wrong signature is rejected with 401 (spec.md User Story 2; FR-017 to FR-024).

### Implementation for User Story 2

- [X] T034 [US2] Create server/git/webhookVerifier.ts. Recognize the provider from its headers: GitHub (`X-GitHub-Event`, `X-Hub-Signature-256` HMAC of the raw body), GitLab (`X-Gitlab-Event`, `X-Gitlab-Token`), Gitea (`X-Gitea-Event`, `X-Gitea-Signature`, and `X-Gogs-Signature` with the same scheme). Compare with `safeEqual` from server/utils/crypto.ts. A request with no provider header is a generic trigger that carries no signature (research.md §3; FR-018, FR-019)
- [X] T035 [US2] Change the body-parser regex for webhooks in server/routes/api/index.ts from a suffix match to `/\.webhooks(\/|$)/` so the raw body is kept for `/gitLinks.webhooks/:webhookKey` (research.md §10)
- [X] T036 [US2] Register the webhook rate limiter in server/utils/RateLimiter.ts (and the `gitLinks.test` limiter from T027) using `RateLimiterStrategy` with `Redis.ephemeralClient` storage (FR-023; AGENTS.md performance rules)
- [X] T037 [US2] Create server/commands/gitSyncRunReceiver.ts. Given a link and a verified request: reject with no change when `TeamPreference.GitSync` is off (FR-047). Record `ignored` for a push to a branch other than `GitLink.branch` (FR-020). Record `paused` when the owner is inactive (uses T076). Otherwise create a `GitSyncRun` with `status` `queued`, `trigger` `provider_push` or `generic_hook`, `providerDeliveryId` and informational `beforeCommit`. For generic requests the payload is only a trigger and its file list is ignored (FR-019). Schedule `GitSyncInboundTask` with `jobId` equal to the link id after commit, non-fatally (research.md §4)
- [X] T038 [US2] Add the public `gitLinks.webhooks/:webhookKey` handler in server/routes/api/gitLinks/gitLinks.ts. Apply the rate limiter. Return 202 with `runId` and `status`, 401 for a failing signature or token, 404 for an unknown key, and 429 when limited. Nothing changes on any failure (contracts/git-sync-api.yaml)
- [X] T039 [US2] Implement the ordered apply loop in server/queues/tasks/GitSyncInboundTask.ts: load queued runs for the link ordered by (`createdAt`, `id`) and move each one through `running` to `succeeded`, `failed` or `waiting`, one at a time (FR-022; data-model.md GitSyncRun state transitions). On a rate-limit error, set `waiting` with exponential backoff starting at 30 seconds and capped at 30 minutes (research.md §9)
- [X] T040 [US2] In server/commands/gitSyncInbound.ts, resolve the target commit that the run points to and never assume the previous commit still exists. When the provider returns 404 for the commit, record `failed` with a sanitized error and change no documents (FR-024; Edge Cases force push and unknown commit). Fall back to stored `lastBlobSha` values when `lastSyncedCommit` is gone (research.md §2)
- [X] T041 [US2] Extend server/commands/gitSyncInbound.ts for updates and removals. Changed files of an existing synced document are applied with `documentUpdater` (server/commands/documentUpdater.ts), which creates new revisions (FR-033). A removed path is archived with the existing archive path only after it is confirmed absent at the target commit (FR-021). A generic request that lists a file as removed while it exists at the target does not archive it (Edge Cases)
- [X] T042 [US2] In server/commands/gitSyncInbound.ts, call `APIUpdateExtension.notifyUpdate` (server/collaboration/APIUpdateExtension.ts) after each applied document so open editors update without reload (FR-032). Store the applied `contentHash` so the resulting document events are dropped by outbound sync (research.md §6)

**Checkpoint**: User Stories 1 and 2 both work. Pushes update Outline, and invalid or ignored pushes change nothing.

---

## Phase 5: User Story 3 - An edit in Outline reaches Git (Priority: P1)

**Goal**: Publishing, editing, moving, archiving or deleting a document in a two-way link results in one commit per document per 60 seconds on the linked branch. Read-only links make no commits.

**Independent Test**: In a two-way link, publish a new document and edit an existing one. Confirm one commit per document appears within 60 seconds of the last edit, the committed file has the title, body and `resource` identifier, and the commit author is the Outline editor with committer `Outline` (spec.md User Story 3; FR-037 to FR-042).

### Implementation for User Story 3

- [X] T043 [US3] Create server/commands/gitSyncOutbound.ts. Render the document with `DocumentHelper.toMarkdown` (server/models/helpers/DocumentHelper.tsx) and write front matter with `type`, `title`, `resource` (`urn:outline:document:<uuid>`, set on first commit, FR-039) and `status` (contracts/okf-git-file.md §3). Skip the commit when the rendered content hash equals `GitSyncedDocument.contentHash` (echo prevention, research.md §6). Commit the single file with author set to the Outline editor's name and email and committer `Outline` (FR-038, GitHub and Gitea). Use the commit messages in contracts/okf-git-file.md §5. Refuse with a `paused` run when the owner is inactive (uses T076), and make no commit for `git_only` links (FR-042; research.md §8)
- [X] T044 [US3] In server/commands/gitSyncOutbound.ts, handle moves, archive, unarchive, restore and delete. A move writes the new path and removes the old one in the same commit (FR-040). Archive or delete removes the file, and unarchive or restore writes it again (contracts/okf-git-file.md §5)
- [X] T045 [US3] In server/commands/gitSyncOutbound.ts, write image and attachment references as the instance's stable attachment redirects using `signedUrlToAttachmentUrl`, so no expiring signed URL is committed. Images are not committed in v1 (research.md §17; AGENTS.md editor rules)
- [X] T046 [US3] Create server/queues/tasks/GitSyncOutboundTask.ts extending server/queues/tasks/base/BaseTask.ts. Use `jobId` equal to the document id and a delay of `max(0, lastCommittedAt + 60 s − now)` (FR-037; research.md §6). Take `MutexLock("git-link:<linkId>")` shared with the inbound task and reschedule when it is busy. Record a `GitSyncRun` with direction `outbound`, trigger `document_change` and the `documentId`
- [X] T047 [P] [US3] Create server/queues/processors/GitSyncDocumentProcessor.ts that listens to `documents.publish`, `documents.update`, `documents.move`, `documents.archive`, `documents.unarchive`, `documents.restore` and `documents.delete`. For documents in a linked collection with direction `two_way`, it schedules `GitSyncOutboundTask` non-fatally. Register it in server/queues/processors/index.ts
- [X] T048 [P] [US3] Update server/policies/document.ts so `update` is denied when the collection's `GitLink.direction` is `git_only`, making those documents read-only in Outline (FR-042; research.md §14)
- [X] T049 [P] [US3] Update server/collaboration/AuthenticationExtension.ts to reject collaborative edit connections for documents in `git_only` links (FR-042; research.md §14)
- [X] T050 [US3] Create server/commands/gitLinkSyncState.ts, which updates `GitLink.lastSyncedCommit` and `GitLink.lastSyncedAt` and clears `GitLink.lastError` after a successful run, and sets `lastError` with a sanitized request and response after a failure (FR-016; data-model.md `GitLink.lastSyncedCommit`, `GitLink.lastError`). Call it from gitSyncOutbound.ts here and from gitSyncInbound.ts in User Story 2

**Checkpoint**: Outbound sync works. Edits in two-way links reach Git within the 60-second bound, and git_only documents are read-only.

---

## Phase 6: User Story 4 - Changes keep the right author and history (Priority: P2)

**Goal**: Git changes are attributed to the matching active workspace member when the commit email matches. Otherwise they are attributed to the link owner, labelled "via Git" with the commit author's name.

**Independent Test**: Push one commit from an email that matches a workspace member and one from an unknown email. The first appears as that member's revision. The second appears as "via Git" with the author's name (spec.md User Story 4; FR-034 to FR-036, SC-005).

### Implementation for User Story 4

- [X] T051 [P] [US4] Add optional `via?: "git"`, `gitAuthorName?: string` and `gitCommit?: string` to the `SourceMetadata` type used by `Revision.sourceMetadata` in server/models/Revision.ts (data-model.md Changes to existing entities; FR-035, FR-048)
- [X] T052 [P] [US4] Create server/commands/gitSyncAttribution.ts. Match the commit author email to `User.email` case-insensitively and exactly for active members only (suspended members never match, FR-034). Otherwise return `{ via: "git", gitAuthorName }` with the link owner as actor (FR-035). The owner stays the authority for every write (FR-036)
- [X] T053 [US4] Pass the attribution from T052 through server/commands/gitSyncInbound.ts into `documentCreator` and `documentUpdater`, so revision `createdById`, "last edited by", activity and notifications name the matched member (FR-049). Set `GitSyncedDocument.lastGitAuthorName` for unmatched authors and store `gitCommit` in `Revision.sourceMetadata` (data-model.md `Revision.sourceMetadata`)
- [X] T054 [P] [US4] Add `lastEditedVia` (`{ type: "git", authorName }` when `GitSyncedDocument.lastChangeSource` is `git` and the author is unmatched) to the document presenter in server/presenters/document.ts (data-model.md Document presenter fields)
- [X] T055 [P] [US4] Show a "via Git" label with the commit author's name in the existing "last edited by" display and revision history components. Locate them with a search for `lastEditedBy` under app/components and app/scenes

**Checkpoint**: Git-made changes are attributed correctly, and Outline edits are attributed as before.

---

## Phase 7: User Story 5 - Renames and moves in Git keep document identity (Priority: P2)

**Goal**: A file that keeps its `resource` identifier and is renamed or moved in Git updates the same document, which keeps its comments, stars and inbound links.

**Independent Test**: Create a document with a comment and a star, let it commit to Git, rename and move the file in Git, and confirm the same document now sits at the new location (spec.md User Story 5; FR-027, FR-028, SC-004).

### Implementation for User Story 5

- [X] T056 [US5] Implement identity resolution in server/commands/gitSyncInbound.ts in this order (contracts/okf-git-file.md §4): a `resource` URN matching an active `GitSyncedDocument` of the link updates and moves that document; a URN matching a document in the collection without a row adopts it; no valid URN with a document at the same path updates it; otherwise create. A second file that claims the same URN is treated as new with a warning (FR-027, FR-028; Edge Cases). Cite `data-model.md` `GitSyncedDocument.documentId` and `GitSyncedDocument.path` for the uniqueness rules
- [X] T057 [US5] In server/commands/gitSyncInbound.ts, move matched documents with the existing `documentMover` (server/commands/documentMover.ts) when the path or parent folder changes, keeping the document ID so comments, stars and inbound links stay (FR-027; SC-004). Update `GitSyncedDocument.path` in the same transaction
- [X] T058 [US5] In server/commands/gitSyncOutbound.ts, make a document that was adopted by path write its `resource` URN on its next Outline commit (contracts/okf-git-file.md §4 rule 3; FR-029)

**Checkpoint**: Renames and moves in Git keep document identity.

---

## Phase 8: User Story 6 - Conflicts keep both versions (Priority: P2)

**Goal**: When the file changed in Git since the last sync and the document has a pending Outline edit, the Git file is preserved and the Outline version is committed beside it as `<name>.outline-conflict.md`. The document shows a conflict notice until a manager dismisses it.

**Independent Test**: Edit a file in Git and the same document in Outline before the next outbound commit. The repository gains `<name>.outline-conflict.md`, the original file keeps the Git version, and the document shows a conflict notice (spec.md User Story 6; FR-041, SC-008).

### Implementation for User Story 6

- [X] T059 [US6] In server/commands/gitSyncOutbound.ts, compare the remote blob SHA with `GitSyncedDocument.lastBlobSha`. On a mismatch, leave the original file untouched, commit the Outline version as `<name>.outline-conflict.md` beside it with message `Outline: <title>`, and set `GitSyncedDocument.conflictPath` and `conflictAt` (FR-041; SC-008; plan.md key decision 6)
- [X] T060 [US6] In server/commands/gitSyncInbound.ts, list conflict copies (`*.outline-conflict.md`) in the run's `skipped` entries with reason `conflict copy`, so they never become documents (contracts/okf-git-file.md §1; quickstart.md Scenario F step 4)
- [X] T061 [P] [US6] Create server/commands/gitSyncConflictDismisser.ts. A manager dismisses the notice by setting `GitSyncedDocument.conflictDismissedAt`. The conflict file stays in the repository (FR-041; spec.md User Story 6 scenario 2)
- [X] T062 [US6] Add the `documents.dismissGitConflict` handler in server/routes/api/documents/documents.ts. Require the `manage` ability on the collection. Load the document from the request and use its canonical UUID for all later queries and writes, including when the request sends a slug (AGENTS.md API rules). Use T061 to dismiss
- [X] T063 [US6] Add the open conflict notice (`conflictPath`, `conflictAt`, only while `conflictDismissedAt` is null) to the document presenter in server/presenters/document.ts. Show it only to users who can manage the collection. This file is also edited in T054, so run after it
- [X] T064 [P] [US6] Render the conflict notice with the existing app/components/Notice.tsx in the document header, with a dismiss action that calls `documents.dismissGitConflict`. Use `handle*` names and accessible labels

**Checkpoint**: Conflicts keep both versions and the notice can be dismissed.

---

## Phase 9: User Story 7 - Readers see where the content comes from (Priority: P2)

**Goal**: Anyone who can read a linked collection, including public share visitors, sees a "Synced with Git" badge with the repository URL without credentials, branch, last synced commit, time and an "Open in Git" link. Signed-in readers see the sync panel. Managers see request and response details for errors.

**Independent Test**: Open a linked collection and its public share as a visitor and as a manager. The badge is visible to both, the sync panel is hidden from the visitor, and the manager sees the request and response of the last error (spec.md User Story 7; FR-013 to FR-016, SC-011).

### Implementation for User Story 7

- [X] T065 [US7] Add the `gitLinks.runs` handler in server/routes/api/gitLinks/gitLinks.ts: paginated, newest first, for signed-in users who can read the collection, presented with server/presenters/gitSyncRun.ts (FR-015; contracts/git-sync-api.yaml)
- [X] T066 [US7] Add the `gitSync` public badge summary and the signed-in `gitLink` manager view to server/presenters/collection.ts. The public share presentation (used by `shares.info` in server/routes/api/shares/shares.ts) gets only the reader view, with no webhook URL, sync panel data or error details (FR-014, FR-015; research.md §13)
- [X] T067 [P] [US7] Create app/components/Collection/GitSyncBadge.tsx: "Synced with Git" with the redacted repository URL, branch, last synced commit and its time, and an "Open in Git" link. Visible to everyone who can read the collection. Accessible per the existing header badge standards (FR-013, FR-014)
- [X] T068 [P] [US7] Mount GitSyncBadge in the collection header in app/scenes/Collection/components/Header.tsx, reading the link only from the collection's data (FR-013)
- [X] T069 [P] [US7] Create app/components/Collection/GitSyncPanel.tsx: recent runs with pagination, the webhook URL and secret for signed-in readers, the owner, progress of a running first import (FR-050), and the last error with request and response for managers only. Hidden from public share visitors (FR-015, FR-016)
- [X] T070 [US7] Open GitSyncPanel from the "Git sync…" action in app/actions/definitions/collections.tsx. This file is also edited in T033, so run after it

**Checkpoint**: Readers see the badge, and only signed-in readers see the panel and webhook details.

---

## Phase 10: User Story 8 - Ownership, takeover and offboarding (Priority: P3)

**Goal**: Managers can change branch, folder, direction and token, unlink, and take over the link. When the owner is suspended or removed, the link pauses, managers are notified, and a takeover resumes syncing and applies the pending pushes in order.

**Independent Test**: Suspend the link owner and confirm no change is applied under their name and that managers are notified. Take over as a different manager and confirm syncing resumes (spec.md User Story 8; FR-043 to FR-047, SC-009).

### Implementation for User Story 8

- [X] T071 [P] [US8] Create server/commands/gitLinkUpdater.ts: change `GitLink.branch`, `folder`, `direction`, `accessToken` (null leaves it unchanged) and rotate `webhookSecret` when `rotateWebhookSecret` is true. Changes apply to later runs. Record `collections.git_link_update` (FR-011; data-model.md `GitLink.branch`, `GitLink.folder`, `GitLink.direction`)
- [X] T072 [P] [US8] Create server/commands/gitLinkDeleter.ts for unlinking. Soft-delete the `GitLink`, drop pending debounced outbound jobs for its documents, and record `collections.git_link_delete`. Documents stay in the collection (FR-011; Edge Cases; data-model.md Retention)
- [X] T073 [US8] Add the `gitLinks.update` and `gitLinks.delete` handlers in server/routes/api/gitLinks/gitLinks.ts, thin, using schema.ts and T071 and T072
- [X] T074 [P] [US8] Create server/commands/gitLinkTakeover.ts: check the `takeover` ability, set `GitLink.ownerId` to the actor, resume paused runs, schedule `GitSyncInboundTask` so queued and paused runs apply in order, and record `collections.git_link_takeover` (FR-045; research.md §8)
- [X] T075 [US8] Add the `gitLinks.takeover` handler in server/routes/api/gitLinks/gitLinks.ts, using T074
- [X] T076 [P] [US8] Create server/commands/gitLinkPauseChecker.ts exporting a function that computes whether a link is paused: the owner is suspended, deleted, or no longer an active team member. It is computed when a run is processed, not stored (data-model.md Derived `isPaused`; research.md §8; FR-044). Used by T025, T037 and T043
- [X] T077 [US8] Create server/queues/processors/GitSyncOwnerProcessor.ts that listens to `users.suspend` and `users.delete`. It notifies managers of the owner's linked collections through the existing notification model (server/models/Notification.ts) and processor pattern in server/queues/processors/UserSuspendedProcessor.ts (FR-044). If an email is sent, follow the AGENTS.md subscription `beforeSend` rule. Register it in server/queues/processors/index.ts
- [X] T078 [P] [US8] Add the workspace Git sync toggle to the existing preferences scene under app/scenes/Settings/, bound to `TeamPreference.GitSync`, visible only to admins (FR-047)
- [X] T079 [US8] Enforce the workspace switch in server/queues/tasks/GitSyncInboundTask.ts and server/queues/tasks/GitSyncOutboundTask.ts. When `TeamPreference.GitSync` is off, the run records `disabled` and does nothing. Links and their settings are kept (FR-047; data-model.md `GitSyncRun.status`)
- [X] T080 [US8] Verify that suspended users' API keys and connected apps cannot change linked content, and add a check in server/policies/document.ts only if the existing suspension checks do not already cover them (FR-046)
- [X] T081 [US8] Add takeover, update and unlink controls for managers to app/components/Collection/GitSyncSettings.tsx, hidden from users without the `manage` ability (FR-011, FR-012). This file is also edited in T032, so run after it

**Checkpoint**: Ownership changes, pause and takeover, and the workspace switch all work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, sanitization audit, documentation of public APIs, release gates and validation

- [X] T082 Create server/queues/tasks/CleanupOldGitSyncRunsTask.ts as a daily cron task (follow the pattern in server/queues/tasks/CleanupDeletedTeamsTask.ts). It deletes `GitSyncRun` rows older than 90 days and hard-deletes `GitSyncedDocument` rows of soft-deleted `GitLink` rows (data-model.md Retention; plan.md Scale/Scope)
- [X] T083 [P] Audit every sync log line, run record and error path in server/git/, server/commands/gitSync*.ts, server/commands/gitLink*.ts and server/queues/tasks/GitSync*.ts. Every error and log must pass through server/git/sanitize.ts, and error-report extras must be sanitized as a whole object (FR-005, FR-016, SC-011; AGENTS.md log sanitization rule)
- [X] T084 [P] Add JSDoc (description, `@param` and `@return` in lowercase with final periods, `@throws` where applicable) to all exported functions and classes in server/git/, server/commands/gitSync*.ts, server/commands/gitLink*.ts and shared/utils/gitRepositoryUrl.ts (AGENTS.md documentation rules)
- [X] T085 Release gate: complete the security review of the provider calls that use `allowPrivateIPAddress` in server/git/providers/*.ts (plan.md Complexity Tracking; spec.md Assumptions). Record the review outcome in plan.md under Complexity Tracking
- [ ] T086 Measure the first import of a 500-file folder against SC-006 (under 5 minutes) and check that the batching in T028 keeps other workspace tasks unblocked. Record the timing in the first import's sync run and in specs/001-git-collection-sync/plan.md
- [ ] T087 Run the validation steps in specs/001-git-collection-sync/quickstart.md for Scenarios A to H, including the design-partner beta flag, and record the outcome for each scenario in that file
- [X] T088 Run `yarn lint`, `yarn format` and `yarn tsc` on the changed files and fix any issues (AGENTS.md code quality rules)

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
- Implementation decision (T001): enum members use PascalCase names (for example `GitSyncRunStatus.Queued`) with the exact `data-model.md` string values, matching the repository's enum style such as `TOCPosition`.
- Implementation decision (T002): `GIT_SYNC_ENABLED` is defined in server/env.ts with `@IsBoolean()` and `toBoolean(environment.GIT_SYNC_ENABLED ?? "true")`, the same pattern as `RATE_LIMITER_ENABLED`.
- Implementation decision (T003): `shared/utils/gitRepositoryUrl.ts` also exports `isValidRepositoryUrl` and `isValidGitFolder`, which the model validators (T009) reuse. `webUrlFor` returns null for non-HTTPS input. `other` uses the Gitea-style `src/branch` web URL because it is served by the Gitea-compatible client.
- Implementation decision (T006): `GitProviderError` and `GitRateLimitedError` are classes extending `Error`, not `http-errors` factories, because they are internal to the sync engine and are mapped to responses by the callers. Their fields hold only text that the caller has already sanitized.
- Implementation decision (T007): `sanitizeGitText` removes known secrets first, then URL user information, `Authorization` text, GitHub and GitLab token formats and sensitive query parameters, and only then truncates (default 2000 characters). Redacting before truncation means a secret is never left partially visible.
- Implementation decision (T008): columns are camelCase (`deletedAt`, `linkId`) to match existing tables such as `share_subscriptions`. The `deleted_at` in T008 refers to this same column. `ownerId` and `createdById` are nullable with `ON DELETE SET NULL`, so a removed owner leaves the link paused rather than deleting it. `skipped` and `warnings` default to `'[]'::jsonb`. The migration is not executed in this environment because no PostgreSQL instance is available.
- Implementation decision (T009): `folder` and `repositoryUrl` are validated with the shared helpers, `webhookKey` is fixed at 43 characters, and `accessToken` and `webhookSecret` use `@Encrypted` on `BLOB` columns. The derived values stay out of the model.
- Implementation decision (T012): associations are declared with `@BelongsTo` and `@ForeignKey` decorators on each model, following `WebhookSubscription`. No `@HasMany` inverses were added to `Collection`, `Document` or `User`, so their existing code is unchanged.
- Implementation decision (T012): the new `collections.git_link_*` and `git_sync.run` events are listed as ignored in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`. The exhaustive `switch` requires a case, and webhook delivery for these events is out of scope for this phase.
- Implementation decision (T013): `GitProviderClient` also exports `GitProviderConnection` (provider, HTTPS repository URL and access token), which the factory and the clients share. `commitFiles` takes `parentCommit`, which GitHub uses as the tree parent and fast-forward check. GitLab and Gitea commit to the branch and ignore it.
- Implementation decision (T014): `GitLimits` sets the tree entry cap at 100,000, the tree response cap at 32 MiB, the JSON response cap at 4 MiB, the per-file cap at `DocumentValidation.maxStateLength` and the aggregate read cap at 256 MiB per run. `readBoundedBytes` stops reading at the cap, which destroys the stream, and can truncate error bodies. `GitTransferBudget` is held by each client, and each client is created for one sync run. `GitLimitExceededError` is added to `server/errors.ts`.
- Implementation decision (T015): all provider calls go through `ProviderHttpClient` (shared by T015 to T017). It uses `redirect: "manual"`, follows at most three redirects, and refuses any redirect to another host or to a non-HTTPS URL. Rate limits are 429, or 403 with an exhausted quota or a `Retry-After` header. The wait comes from `Retry-After`, then `X-RateLimit-Reset`, then 30 seconds. GitHub Enterprise hosts use `<origin>/api/v3`. Recursive tree responses that set `truncated` fall back to the contents endpoint, one level at a time.
- Implementation decision (T016): the GitLab commit result carries a warning that the token user is the committer. The sync task records it in the run, which keeps the FR-038 deviation visible. GitLab tree listings use the `path` parameter. A 404 from that endpoint is checked against the commit, so a missing commit fails the run and is never read as a deleted folder.
- Implementation decision (T017): Gitea commits use the multi-file contents endpoint, which records both the author and the committer. The client also serves provider `other`, as FR-002 requires.
- Implementation decision (T018): `createGitProviderClient` takes a plain connection (provider, repository URL, token) rather than the `GitLink` model, so `server/git/providers` has no Outline model imports.
- Implementation decision (T019): `OKFHelper.serialize` is now public (with JSDoc) so `writeOKFFile` reuses the existing front matter serializer. An `index.md` file with no title takes its folder's name, and `okfFileNameFor` maps reserved slugs to the `-document` suffix. A non-UUID `resource` is ignored with a warning. Front matter is parsed with js-yaml's CORE schema, so dates are not converted.
- Implementation decision (T020): `diffGitTrees` returns a file as removed only when it is absent from the target tree altogether. A file that is still present but is now an LFS pointer, a submodule or a skipped type is reported as skipped and keeps its document. LFS pointers are identified by blob SHA through `lfsPointerShas`, because the pointer text is only known after the blob is read. A directory replacing a file counts as a removal.
- Implementation decision (T021): the `read`, `manage` and `takeover` abilities target the `GitLink` model. `manage` and `takeover` require update rights on the link's collection (FR-012). The collection association must be loaded, otherwise the check denies access. Creating a link before a row exists is checked directly against the collection's `update` ability.
- Implementation decision (T022): `server/routes/api/gitLinks/index.ts` re-exports the schemas for now. The route handler module `gitLinks.ts` is created by T027, and the entry switches to its default export then. Path parameters have no existing schema pattern in the repo, so `GitLinkWebhookKeySchema` uses `params` on `BaseSchema`. The webhook key is 43 characters, following data-model.md, as the T022 note above says.
- Implementation decision (T015 to T017): the shared fetch mock at `server/utils/__mocks__/fetch.ts` is used by the three provider client tests. Plugin tests that depend on the database already fail without PostgreSQL, and the same failures occur without this mock.
- Implementation decision (T023): the create command writes the first-import `GitSyncRun` (status `queued`) in the same transaction as the link, so the sync panel shows it at once (FR-050). The import task then processes it.
- Implementation decision (T023): a token embedded in the URL is taken from the password when present, otherwise from the user name, which covers both deploy tokens and personal access tokens written as `https://<token>@host`.
- Implementation decision (T023): the `webhookSecret` is generated only for GitHub, GitLab and Gitea, as FR-010 states. `other` links receive no secret, and their generic triggers carry no signature. A duplicate active link maps to 409 through a new `ConflictError` in `server/errors.ts`.
- Implementation decision (T024): the connection test resolves its token in this order: the form token, then a token embedded in the URL, then the stored token. The stored token is used only when the provider and redacted URL match the stored link, so it is never sent to a different host. A successful test returns `status` null, because the provider call does not report one.
- Implementation decision (T025): `gitLinks.info` returns the manager view to managers and the reader view to other signed-in readers. The reader view has no webhook URL. FR-015 allows signed-in readers to see the webhook URL, so the sync panel (US7) must add it. The presenters are named exports and are not added to `server/presenters/index.ts`.
- Implementation decision (T026): the run presenter exposes `progress` as `processed` and `total` only, and keeps the resume cursor internal. `error` is null for non-managers. The route that lists runs is not in this phase, so the presenter has no caller yet.
- Implementation decision (T027): `gitLinks.test` uses the existing `RateLimiterStrategy.TenPerMinute` directly, because the rate limiter takes a strategy object and needs no webhook part. T036 stays open for the webhook limiter. `gitLinks.create` and `gitLinks.test` return 400 when `GIT_SYNC_ENABLED` is off or the workspace `GitSync` preference is off, and reject personal collections. Create and test check update rights on the collection, because no link row exists yet.
- Implementation decision (T028): the task job ID is the link ID, as T037 requires. Continuation jobs have no job ID, so a batch that schedules more work is not dropped while its own job is active. A busy lock reschedules after 30 seconds. Known gap for T037 and T039: a webhook run committed after the final queue check, while the job is still active, is dropped by the job ID deduplication. The receiver or the apply loop must re-check the queue.
- Implementation decision (T028): the task applies 50 files per invocation, recomputes the tree diff for each batch, and resumes from `progress.cursor` in the sort order of `compareInboundPaths`. Runs for a paused owner stay queued until takeover (US8). Provider and size errors fail the run and set `GitLink.lastError`. Rate-limit backoff with `waiting` status is left to T039.
- Implementation decision (T029): a file's parent is the nearest synced index file up the folder chain, not only its direct folder's index. This is a generalization of FR-026 that keeps nesting when a folder has no index. `contentHash` is the SHA-256 of the document Markdown without the title, so T043 must hash the same rendering to prevent echoes.
- Implementation decision (T029): a file whose GitSyncedDocument already exists with a different blob is skipped with reason `already-synced` until T041 applies updates. A file with the same blob is reported as unchanged, which makes retries safe. Only Markdown files become documents, so images are ignored for now. Unexpected per-file errors become warnings with reason `error`, and provider errors fail the run.
- Implementation decision (T031): `GitLinksStore` extends `Store<GitLink>` and is keyed by collection ID. The client model's `id` is the collection ID, and the link ID is kept in `linkId`, because reader views have no link ID. Generic RPC actions are disabled, and loads use `KeyedCoalescedFetch`. The store is registered in `RootStore` as `gitLinks`.
- Implementation decision (T032): after a successful save the form shows the link summary with the webhook URL and secret. Editing an existing link needs `gitLinks.update`, which is not part of this phase, so an existing link is shown read-only.
- Implementation decision (T033): `GIT_SYNC_ENABLED` is marked `@Public` in `server/env.ts` so the client can read it from `window.env`. The action also needs collection update rights and a non-personal collection. `hasWebhookSecret` and the connection result type are in `shared/types/gitSync.ts`, so client and server share them.
- Implementation decision (T076): `isGitLinkPaused(link)` in `server/commands/gitLinkPauseChecker.ts` is complete. It reads the owner, which must be loaded. An owner that is not loaded or is deleted counts as paused, and a suspended owner or one from another workspace counts as paused. The call sites in T037 and T043 come with those tasks.

- Implementation decision (T037): the receiver schedules `GitSyncInboundTask` with job ID `<linkId>:<runId>` instead of the link ID, which resolves the known issue in T028. A job ID for the link is dropped while a job for that link is active, so a run committed in that window would never be applied. A job per run is never deduplicated away, and the link mutex keeps the order. The task also schedules a continuation while any queued, running or waiting run remains, so no run depends on a later job.
- Implementation decision (T037): the receiver returns 202 only after the run is recorded and nothing else changes. When Git sync is off for the deployment or workspace, it returns 202 with status `disabled` and a null `runId` and records nothing, which keeps the contract's status enum. Signature checks run first, so a failing request gets 401 and no receipt.
- Implementation decision (T037): a non-push provider event (such as GitHub `ping`) is recorded as `ignored`, so every accepted delivery leaves a run. A branch deletion (all-zero `after`) is `ignored`. A provider push whose `ref` is missing is `ignored`, because the branch cannot be confirmed. A generic trigger is checked against the branch only when its payload names one. The generic file list is never read.
- Implementation decision (T037): a signed provider push stores its `after` commit as `targetCommit` (the commit it points to, FR-021). A generic trigger leaves it null, so the apply loop resolves the branch head when the run starts. The `before` commit is informational only.
- Implementation decision (T037): if scheduling the task fails after commit, the run stays `queued` and is processed by the next job for the link, and the receipt still succeeds (non-fatal, per the task). A link with no later activity keeps that run queued until a new event or takeover schedules work.
- Implementation decision (T036): the webhook limiter is one shared limiter under the fixed path `/api/gitLinks.webhooks`, keyed by client address, using `RateLimiterStrategy.SixHundredPerMinute` (600 per minute per address). Keying by the webhook key would create a limiter in memory for every random key, so the limit is generous because provider delivery hosts are shared by many workspaces. The `rateLimiter` middleware gained an optional `path` setting for this. The `gitLinks.test` limiter is unchanged.
- Implementation decision (T038): the handler throws 404 for an unknown key and 401 for a provider request that fails its signature or token, both before any write. The 429 comes from the limiter before the lookup. The body is `{ runId, status }` at the top level, as the contract shows.
- Implementation decision (T034): provider detection checks GitHub, then GitLab, then Gitea and Gogs. A request is verified with the scheme of the provider its headers name, even if that differs from the link's provider, since both use the same link secret. Gitea's `X-Gitea-Signature` takes precedence over `X-Gogs-Signature`. A provider request on a link with no secret (provider `other`) is rejected.
- Implementation decision (T039): a rate-limited run is set to `waiting` with its consecutive attempt count and `retryAt` stored in `GitSyncRun.error`, so no new column is needed. The delay is the larger of the exponential schedule (30 s, doubling per attempt) and the provider's retry-after, capped at 30 minutes (`gitRetryDelay`). A waiting run keeps its place, and later runs wait behind it. A successful batch clears the attempt count.
- Implementation decision (T039): a batch is applied as one list of operations, changed Markdown files parents first and then removals in path order, and the cursor is the path of the last operation. Each batch is idempotent because files are compared by blob SHA, so a retry after a rate limit repeats no change.
- Implementation decision (T039): runs for a paused or sync-disabled link stay `queued` (they are not moved to `paused` or `disabled` after receipt). The takeover task (US8) must requeue `paused` runs and must also handle queued runs, which is a gap for the takeover task (US8) to close.
- Implementation decision (T040): the target tree is listed before any file is applied, so a target commit the provider cannot find fails the run with a sanitized error and no document changes. If the last synced commit is gone (a force push), the previous state is read from the stored blob SHAs of the synced documents, so changes are still computed without assuming the old commit exists.
- Implementation decision (T041): an existing synced file whose blob changed updates its document with `documentUpdater` as a new revision. This replaces the earlier `already-synced` skip. A document that is archived or deleted in Outline is not restored by Git, so the file is skipped with `document-archived` or `document-unavailable`.
- Implementation decision (T041): a removed path is archived with `archiveWithCtx` only when `planInboundOperations` confirms it is absent from the target tree listing. Its synced record is then soft-deleted, so a file added at the same path later is synced as a new document rather than matched to the archived one.
- Implementation decision (T042): after each applied document (created or updated), `APIUpdateExtension.notifyUpdate` runs after the transaction commits, and a failure is logged only. The `Document` update hook also notifies, so an update can produce two notices. This is harmless, and the explicit call follows the task.
- Implementation decision (T041): the apply loop validates removals with the target listing. `GitSyncRun.error` gained optional `attempts` and `retryAt` fields for the waiting state.
- Test coverage (T034, T037, T039): pure logic is tested in `server/git/webhookVerifier.test.ts`, `server/git/inboundPlan.test.ts` and `server/commands/gitSyncRunReceiver.test.ts`. The database-backed paths (the receiver transaction, the webhook route, the apply loop and the archive and update transactions) are not tested, because no database runs in this environment. They need integration tests before release.

- Implementation decision (T043): the file name keeps its directory and name for the life of the document. Only the form changes (a leaf becomes `<name>/index.md` when it gets children), and a move event recomputes the canonical path. A title change updates the front matter, not the file name, so files that Git created are never renamed on a content edit.
- Implementation decision (T043): `contentHash` is `contentHashFor` over the title, summary, publication status and the Markdown body rendered by `DocumentHelper.toMarkdown` without the title, with attachment links rewritten. Inbound writes store the same hash through `renderOutboundContent`. `Document.text` is only set on create and revision restore, so the earlier `hash(document.text)` would be stale after an update.
- Implementation decision (T043): the commit author is the user who made the change, falling back to the link owner. The committer is `Outline` with the email `outline@<host of env.URL>`, which the spec does not fix. An unchanged document, including an echo of an applied repository file, makes no commit and no run.
- Implementation decision (T043, T045): the Markdown is rendered without CommonMark, as `Document.text` is, so the echo hash matches. Images are not committed in v1. Signed attachment URLs in the body are replaced by `signedUrlToAttachmentUrl`, and other URLs are kept.
- Implementation decision (T043): `OKFHelper.status` is now public, so the outbound front matter uses the export's status mapping. `renderOutboundContent` and `contentHashFor` are exported for inbound use.
- Implementation decision (T046): `GitSyncedDocument.lastCommittedAt`, which already exists, holds the commit time for the debounce. The processor computes the delay when it schedules, and the job ID is the document ID, so edits within the window share one commit. A move, and a follow-up job, is scheduled without a job ID, so it is never dropped behind a pending edit.
- Implementation decision (T046): an edit that lands while a commit runs is not queued, because the job for the document is still active. The task checks `updatedAt` after the commit and schedules a follow-up job when the document changed. A parent whose layout changed is committed right away, without the debounce.
- Implementation decision (T046): the link's `lastSyncedCommit` moves to the outbound commit only when the remote head equals the last synced commit. When the repository has changes not yet applied, they stay pending for the inbound loop, which then skips the outbound file because its blob SHA is stored. `lastSyncedAt` and the cleared `lastError` are always updated.
- Implementation decision (T046): `commitPlan` reads back the blob SHA of the written file after the commit, which is stored for echo prevention. It does not compare the remote blob with `lastBlobSha` before the commit. That is the conflict check for T059, which must go before `commitFiles`. Until T059, an outbound commit overwrites a file changed in Git.
- Implementation decision (T047): `GitSyncDocumentProcessor` is registered automatically, because `server/queues/processors/index.ts` loads every module in the directory, so the index is not edited. The collection is read from the document, which also covers deleted and moved documents. A document moved out of a linked collection keeps its row, and its file stays in the old repository in v1.
- Implementation decision (T048, T049): `Collection` has a `gitLink` association. `Document.withMembership` includes it with only `id` and `direction`, so the token is not loaded. `update` is denied for a git only collection. Archive, move and delete depend on `update` in the policy, so they are denied too. Sync writes use the new `syncUpdate` ability, which is the owner's edit right without the git only check (FR-036). The inbound update and archive use it.
- Implementation decision (T049): the connection for a git only document is read only, as for any document the user cannot update, so the document still loads for viewing. The check is explicit, so it does not depend on the policy alone.
- Implementation decision (T050): the link state is written in `GitSyncInboundTask` (`applyBatch`, `failRun`) and in `GitSyncOutboundTask`'s command, not in `gitSyncInbound.ts`, which only handles one file. Both call `recordGitLinkSynced` and `recordGitLinkFailed` in `server/commands/gitLinkSyncState.ts`, which also holds the error description helpers that were in the inbound task.
- Implementation decision (T046): the inbound apply loop now selects and counts only runs with direction `inbound`, so an outbound run that shares the link lock is never applied as an inbound run. The takeover task (US8) must apply the same filter when it requeues paused runs, which is a gap to close there.
- Implementation decision (T043, T059): a file or folder name that is already taken by a sibling gets a numeric suffix in creation order, and a path that another synced document holds records a failed run. The path is resolved from the folder of the synced parent, so an existing parent folder is never re-derived from its title.
- Test coverage (T043 to T050): pure logic is tested in `server/git/outboundPaths.test.ts`, `server/commands/gitSyncOutbound.test.ts` and `server/policies/utils.test.ts`. The database-backed paths (the outbound command and its transactions, the task, the processor, the document policy rules and the collaboration connection) are not tested, because no database runs in this environment. They need integration tests before release.
- Implementation decision (T051): the `SourceMetadata` type is in shared/types/attachments.ts, not server/models/Revision.ts, so the fields go there. `Revision.createFromDocument` takes an optional fourth argument for extra source metadata, which the Git sync uses.
- Implementation decision (T052): the commit author's email is compared with `User.email` using lower-case equality in the database, scoped to the link owner's team and to `suspendedAt` null. `matchActiveMember` repeats the check in code and treats an email held by more than one active member as no match, because the change could not be attributed to one person. A team suspension is not checked.
- Implementation decision (T052): the provider clients gain `getCommitAuthor`, which reads the author of a commit by SHA (GitHub `git/commits/{sha}`, GitLab `repository/commits/{sha}`, Gitea `commits/{sha}`). The inbound task calls it once per batch for the run's target commit, so a push with several commits attributes every file in the batch to the author of the target commit. The Gitea response shape is not checked against a live instance, and the new method has no provider test yet.
- Implementation decision (T053): the write runs with the matched member as the context user, after the link owner passes `authorize`. Events, `lastModifiedById` and notifications then name the member, while the owner remains the authority (FR-036). `Document.publish` grants access only for explicit owner IDs, so the member gains no membership. Archiving a removed file stays with the owner, because T053 covers creates and updates only.
- Implementation decision (T053): the revision is written in the inbound transaction with its `sourceMetadata`, and it is skipped when the title and content match the latest revision. The revisions processor then skips the same change, so one revision is recorded. The processor alone could not store `gitCommit`.
- Implementation decision (T053): `GitSyncedDocument.lastGitAuthorName` is null when the author is a member, and an empty string when the author is not a member and has no name. This keeps "via Git" shown for an unnamed author, and the empty string is never shown as a name.
- Implementation decision (T054): `lastEditedVia` is not a column. `presentDocuments` loads the Git edits of the page in one query, filtered to `lastChangeSource` git, and `presentDocument` loads them alone when it is called without that map. Public shares omit the field. The logic is in server/presenters/lastEditedVia.ts.
- Implementation decision (T055): nothing in app/ uses `lastEditedBy`. The "last edited by" text is built in app/components/DocumentMeta.tsx from `updatedBy`, so the label is applied there, and the revision list label is applied in app/scenes/Document/components/History/utils.ts. The shared label is in app/utils/gitAuthor.ts. The document banner in app/scenes/Document/components/Notices.tsx still names `updatedBy`, which is a gap to close.
- Test coverage (T051 to T055): the matching rules, the source metadata builders, the unmatched author handling and `lastEditedViaFor` are tested in server/commands/gitSyncAttribution.test.ts and server/presenters/lastEditedVia.test.ts. The database-backed paths (the inbound transaction, the revision write and the presenter batch query) are not tested, because no database runs in this environment.
- Implementation decision (T056): identity follows contracts/okf-git-file.md §4 in `resolveInboundIdentity`. A URN only identifies an active document of the same collection, so a URN for a deleted or other-collection document falls through to path matching, and the outbound commit later writes the current URN. A URN that another file already claims makes the file new, with a warning. The claim holds when another path of the target tree still has the blob the document was last synced from (`isClaimedByOtherFile`).
- Implementation decision (T056): a document without a sync record is matched by path by recomputing its canonical path, as the outbound command would write it. The candidates are documents whose titles contain the words of the file name. A document that already has a record for the link is never matched, so it is not moved by path.
- Implementation decision (T056): a file that would take a path held by another active record is skipped with reason `path-taken` and a warning, because the active path is unique per link (data-model.md `GitSyncedDocument.path`). The record of the other file is not changed.
- Implementation decision (T057): a matched document moves with `documentMover` only when its file path changed, or when a URN adopts a document into the file's location. The parent comes from the nearest synced index file. The move and the row's new path are written in one transaction, the document ID is kept, and the write is authorized as `syncUpdate` (FR-036). A soft-deleted row of the same document is restored, because the (linkId, documentId) index is not partial.
- Implementation decision (T058): a document adopted by path gets the sentinel `PendingResourceContentHash` as its record hash. The next outbound commit then sees a content change and writes the URN (FR-029). The inbound update of that document may trigger this commit at once, which is one commit that carries only the URN.
- Implementation decision (T059): the remote blob at the head commit is checked for the document's previous path before any write, including updates, moves and removals. A missing remote file counts as changed. On a conflict the Outline version is committed to `<name>.outline-conflict.md` beside the previous path, with the message `Outline: <title>`, and the Git file is not touched. The record keeps its path, blob and content hash, so the Git change stays pending for the inbound loop, and the link does not move. A new conflict on a dismissed notice reopens it.
- Implementation decision (T059): a conflict copy that already exists is replaced with its current blob SHA as the previous blob, so the copy always holds the latest Outline version. When no inbound run applies the Git change, the conflict repeats on each later Outline commit until someone resolves it in Git or Outline.
- Implementation decision (T060): conflict copies are already listed by `diffGitTrees` (server/git/treeDiff.ts) with the skip reason `conflict copy`, as contracts/okf-git-file.md §1 requires. The reason was previously `conflict-copy`, and treeDiff.test.ts is updated. The inbound run takes these entries from the diff, so gitSyncInbound.ts has no separate change for T060.
- Implementation decision (T061): `gitSyncConflictDismisser(ctx, { linkId, documentId })` sets `conflictDismissedAt` on the open record and returns false when no notice is open. The conflict copy stays in the repository (FR-041).
- Implementation decision (T062): the handler uses the `manage` ability of the document's link, which requires update rights on its collection (FR-012), because Collection has no `manage` action. A document outside a collection gets 404. Every later query uses the loaded document's canonical ID. The response presents the document with an empty notice map, because the dismissal is not committed while the presenter reads.
- Implementation decision (T063): `loadGitConflicts` in server/presenters/gitConflict.ts returns open notices only to users who pass `manage` on the link, and only for signed-in presentations. Public shares do not include the field. The batch is loaded once per page in `presentDocuments`.
- Implementation decision (T064): the notice renders in app/scenes/Document/components/Notices.tsx, above the title beside the archived and deleted notices, rather than in the Header toolbar component. The dismiss action calls `documents.dismissGitConflict` through the `DocumentsStore.dismissGitConflict` action. Its spacing rule is shared with the existing document notice in Document.tsx.
- Test coverage (T056 to T064): pure logic is tested in server/git/outboundPaths.test.ts (conflict copy path), server/commands/gitSyncOutbound.test.ts (conflict decision and commit message) and server/commands/gitSyncInbound.test.ts (identity order and claim check). The database-backed paths (identity lookups, moves, adoption, the conflict commit, the dismissal route and the presenter batch) are not tested, because no database runs in this environment. They need integration tests before release, including a rename that keeps comments, and a conflict that keeps both versions.
- Implementation decision (T065): `gitLinks.runs` returns `{ data, pagination: { limit, offset } }` with no total count, as the contract lists only limit and offset. The client treats a page shorter than the limit as the last page. A collection without a link returns an empty page. Runs are not kept in a MobX store; `GitLinksStore.fetchRuns` returns one page at a time. The sanitized `error` is present only for managers, as in the presenter.
- Implementation decision (T066): `presentCollection` takes `user` and `gitLink` options, and adds `gitSync` and `gitLink` only when `gitLink` is passed. `collections.info` and `shares.info` load the link with its owner, which keeps other callers (lists, websockets, exports) from clearing the badge on the client or leaking link data. The viewer is public when the collection is presented publicly or no user is given, which fails closed. A signed-in reader gets the webhook URL and owner name. A manager also gets the webhook secret, the token flag and the last error. The helper `presentCollectionGitSync` is the testable core, covered in `server/presenters/collection.test.ts`.
- Implementation decision (T066): the webhook secret is shown only to managers, not to every signed-in reader as the brief allowed. The secret is a credential (SC-011), and FR-015 requires only the webhook URL for readers. The sync panel therefore shows the secret only when the store payload includes it, which happens for managers only.
- Implementation decision (T066): `gitLinks.info` and `gitLinks.runs` decide manage rights with `canManageCollectionGitLink(user, collection)`, which uses the collection loaded with the actor's membership. The old check `can(user, "manage", link)` used a link whose included collection had no membership, so non-admin editors with the Admin permission were shown the reader view. The helper lives in `server/policies/gitLink.ts` and is used by `GitLink` manage and takeover too.
- Implementation decision (T067): the badge is a `section` labelled by its own heading, with the repository, branch and commit in a description list. It is a sibling of the page heading, because a section cannot sit inside the `h1`. It is also mounted on the public share page (`app/scenes/Shared/Collection.tsx`), since that page renders its own heading and not the collection header (FR-014).
- Implementation decision (T068): the header reads `collection.gitSync` only, so the badge changes when the collection is reloaded. Creating or updating a link through the settings form does not update the collection model until the collection is fetched again. The collection header therefore shows the new badge after the next collection load.
- Implementation decision (T069): `GitSyncSettings.tsx` now exports only the form (`GitLinkForm`). The summary of a linked collection moved into `GitSyncPanel.tsx`, which the "Git sync…" action opens. The panel shows the owner, the webhook URL (readers and managers), the webhook secret (managers), the last error with request and response (managers), the paused notice, and a paginated list of runs with ten per page.
- Implementation decision (T069): the progress of a first import (FR-050) is read from the first page only. A first import run that is queued, running, waiting or paused is shown above the list, with `processed / total` when the run reports progress. Older pages do not show it.
- Implementation decision (T070): the "Git sync…" action is visible to everyone who can read a linked collection, so readers can open the sync panel (quickstart Scenario G). Managers get the form for an unlinked collection, and readers see a short note instead. The `canManage` prop comes from the policies store when the action runs.
- Implementation decision (T071): `gitLinkUpdater` (the `GitLinkUpdate` type in server/commands/gitLinkUpdater.ts) accepts branch, folder, direction, accessToken and rotateWebhookSecret only. The provider and repository URL are not changed by an update, because a different repository needs a new link and import. `GitLinkUpdateRequestSchema` drops those two fields to match.
- Implementation decision (T071): a null or omitted access token keeps the stored token, as the brief requires. No API removes a stored token, and the schema comment now says so. `rotateWebhookSecret` has no effect for providers without a webhook secret.
- Implementation decision (T071): changing the branch or folder clears `GitLink.lastSyncedCommit`. The next run then compares against an empty tree, so documents are not archived because the source moved, and matching uses URN and path.
- Implementation decision (T072): unlinking soft-deletes the link in the request transaction and removes queued outbound commits for the link's documents after commit (`dropPendingOutboundJobs`). Failures are logged. The outbound task already finds no active link and does nothing, so a job that cannot be removed is harmless. `GitSyncedDocument` rows stay until retention.
- Implementation decision (T073, T075): update, unlink and takeover stay available while workspace Git sync is off, so the configuration can be managed. Only creating a link is refused. Each handler loads the collection with the actor's membership and checks `canManageCollectionGitLink`, which is the same rule as the `manage` ability.
- Implementation decision (T074): takeover is allowed when the actor may manage the collection, is not suspended, and belongs to the link's workspace (`isTakeoverEligible`). Paused inbound runs are set to queued in creation order, and the inbound task is scheduled as a continuation after commit, so it is never deduplicated. No `takeover_resume` run is recorded, so that trigger value stays unused.
- Implementation decision (T074): a paused provider push now keeps its `after` commit as `targetCommit` (server/commands/gitSyncRunReceiver.ts), so a takeover applies the pushed commit rather than the current branch head.
- Implementation decision (T077): the owner notice is an in-app notification of the new event `git_sync.owner_paused`, so no email is sent and the AGENTS.md `beforeSend` rule does not apply. Recipients are active members of the workspace who may manage the collection, excluding the owner (`selectGitSyncNoticeRecipients`). The notice is created whatever the member's notification settings, because FR-044 requires managers to be notified.
- Implementation decision (T078): the switch is in Settings > Security, the workspace settings scene that holds the team preferences, shown only to admins. Preferences.tsx is per user and holds no team preferences.
- Implementation decision (T079): while workspace Git sync is off, the inbound task records every pending run of the link (queued, running, waiting, paused) as `disabled`, and does nothing else. A later push starts a new run from the last synced commit, and a first import that was disabled is applied in full because the commit is null. The outbound task records one `disabled` document-change run for each commit attempt.
- Implementation decision (T080): verified, with no policy change. The authentication middleware rejects suspended users after the OAuth, API key and session paths (server/middlewares/authentication.ts), and `getUserForJWT` rejects them for collaboration. `CollaborationAuthorizationProcessor` closes live sockets on `users.suspend`.
- Implementation decision (T081): the manage controls are rendered by the sync panel only when the viewer may manage the link. Takeover is offered to every manager, and unlink asks for confirmation in a dialog. The collection header badge updates after the collection is reloaded, as noted for T068.
- Test coverage (T071 to T081): pure logic is tested in server/commands/gitLinkPauseChecker.test.ts, server/commands/gitLinkTakeover.test.ts (eligibility), server/commands/gitLinkUpdater.test.ts (the null access token behavior and the commit reset) and server/queues/processors/GitSyncOwnerProcessor.test.ts (recipient filtering). The database paths (update, unlink and takeover commands, the queue job removal, the paused run resume, the disabled runs and the owner notices) are not tested, because no database runs in this environment. They need integration tests before release.
- Implementation decision (T082): the retention cutoff is `getGitSyncRunRetentionCutoff(now)` (90 days), exported with a test in server/queues/tasks/CleanupOldGitSyncRunsTask.test.ts. The task deletes up to `limit` runs older than the cutoff, and up to `limit` synced document rows whose link is soft-deleted. The second selection joins through the soft-deleted link, so each daily run makes progress even when many links were unlinked. Its hard delete includes rows that were soft-deleted on their own. The task is a daily `CronTask`, discovered by the registry in server/queues/tasks/index.ts. The database path is not tested here, because no database runs in this environment.
- Implementation decision (T083): fixed three logs that passed raw error text. `gitLinkDeleter` (two warnings), `notifyEditors` in server/commands/gitSyncInbound.ts and the failed-run warning in GitSyncInboundTask now pass `errToString(err)` through `sanitizeGitText`, with the link token as a known secret where one is in scope. The audit found no logger call that passes a link or run object as extra data. Provider errors are sanitized in ProviderHttpClient, and run and link errors go through `describeGitSyncError`.
- Implementation decision (T083): `server/utils/fetch.ts` logged the whole request `init` at silly level, including the provider token headers. The log now records only the method and redirect policy, and the URL. This changes a debug line that every fetch caller shares, and no test depended on it.
- Implementation decision (T084): the repository uses `@returns` in about 2,000 places and `@return` in 20, so the in-scope JSDoc keeps the `@returns` tag, which is the repository convention. Each `@param` and `@returns` description now starts lowercase and ends with a period (281 lines changed, only plain English words lowercased, product and technical names kept). No exported declaration in the scope lacks a JSDoc block, and the one private method that throws without `@throws` is documented for its callers.
- Implementation decision (T085): the review and its outcome are in plan.md under Complexity Tracking. The branch name was a real host-steering defect. A `..` branch moved the request to another API path on the same host with the link token. It is fixed by `isValidGitBranch`, applied in the route schema, and by a dot-segment guard in `ProviderHttpClient.send`.
- Implementation decision (T085): the private-network reach is kept as the spec requires, and the two residual risks (loopback and link-local reachable from a manager-chosen HTTPS host, and response text returned to managers through Test connection) are recorded in plan.md for the spec owner. A deny list would need the fetch helper to accept `denyIPAddressList`, which is a follow-up.
- Implementation decision (T086): not performed. Neither PostgreSQL nor Redis runs here, and no provider test repository or token is available. No timing is claimed, and the note is recorded in plan.md. The first import's sync run record cannot be written without a database, so the note is in plan.md and here. T086 stays unchecked.
- Implementation decision (T087): not performed. The Docker daemon is reachable but has no containers. No database, Redis or provider is available, and scenarios A to H need a provider repository and a token. The outcome of each scenario is recorded as not verified in quickstart.md section 13. The `verify-outline` skill was not run for that reason. T087 stays unchecked.
- Known gap resolved (T068): `GitLinksStore` reloads the collection after a link is created, updated or deleted (`refreshCollection`), so the header badge follows the saved link without a page reload. A failed reload does not fail the saved change. Covered by a new case in app/stores/GitLinksStore.test.ts.
- Test infrastructure (provider tests): `GitHubClient.test.ts`, `GitLabClient.test.ts` and `GiteaClient.test.ts` mocked `@server/utils/fetch` with `vi.mock`, which never applied. The test setup loads the API router eagerly, through the plugin entry points and `gitLinkConnectionTester`, so `ProviderHttpClient` kept the real `fetch` binding. Every test in the three files failed before this change. They now use the MSW server that the setup already runs, as plan.md Testing describes. The assertions on `allowPrivateIPAddress` and the `timeout` option were dropped, because MSW cannot see the fetch wrapper's options. The redirect behavior is still covered.
- Implementation decision (T088): `package.json` has no `tsc` script, so `corepack yarn tsc --noEmit -p tsconfig.json` was run. It exits 0 with no errors. `corepack yarn lint` exits 0 with 0 errors and 234 warnings repository-wide, and none of the warnings are in the git sync files. `corepack yarn oxfmt --check` on the 120 changed TypeScript files reports that all files use the correct format, so `yarn format` was not needed to rewrite them. The 26 git sync and fetch test files pass: 270 tests.
