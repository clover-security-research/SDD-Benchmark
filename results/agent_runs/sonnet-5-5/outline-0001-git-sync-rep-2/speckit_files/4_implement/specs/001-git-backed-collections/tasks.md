---

description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/webhook.md, contracts/file-format.md, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md require Vitest suites per user story, with a shared fake in-memory Git provider. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1 to US8). Setup, Foundational and Polish tasks have none.
- Field constraints are defined in `data-model.md`. Tasks cite them as `data-model.md Entity.field` and do not restate them.

## Path Conventions

Web application monorepo: `server/`, `app/`, `shared/` at the repository root, as laid out in plan.md (Project Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, shared types and constants

- [X] T001 Add the `isomorphic-git` dependency with `yarn add isomorphic-git`, confirm its license and that it installs, and update `yarn.lock`. If unsuitable, record in a code comment in `server/services/git/SmartHttpProvider.ts` that "Other Git server" ships inbound-only (plan.md Risks).
- [X] T002 [P] Create shared enums and interfaces (`GitProvider`, `GitLinkDirection`, `GitLinkStatus`, `GitRepositoryVisibility`, `GitLinkFileKind`, `GitSyncRunOutcome`, `GitSyncTrigger`, badge/reader/manager presentation shapes from contracts/api.md) in `shared/types/gitSync.ts`, using the values defined by `data-model.md` GitLink.provider, GitLink.direction, GitLink.status, GitLink.repositoryVisibility, GitLinkFile.kind, GitSyncRun.direction, GitSyncRun.trigger and GitSyncRun.outcome.
- [X] T003 [P] Create limit constants in `shared/utils/gitSync.ts`: `GIT_SYNC_MAX_FILES` (5000), 1 MB file limit, 2 KB excerpt limit, 60 s outbound debounce, run retention of 100, webhook rate limit of 120 per minute and replay key TTL of 24 h (plan.md Constraints, contracts/webhook.md). Mark tunable values with a comment.
- [X] T004 [P] Add `GitSync` (boolean, default true) to `TeamPreference` and its defaults/typing in `shared/types/team.ts`, per `data-model.md` TeamPreference.GitSync.
- [X] T005 [P] Add event names `gitLinks.create`, `gitLinks.update`, `gitLinks.delete`, `gitLinks.takeover`, `gitLinks.sync` to the event types in `server/types.ts` (data-model.md "Changes to existing tables").

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, provider abstraction, safe fetch, locking and the fake provider. No user story can start until this is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create migration for `git_links` in `server/migrations/` (generate with `yarn sequelize migration:create --name=create-git-links`), implementing all fields, the unique index and FK indexes from `data-model.md` GitLink.collectionId (cascade delete), GitLink.teamId, GitLink.ownerId, GitLink.provider, GitLink.repositoryUrl, GitLink.branch, GitLink.folder, GitLink.direction, GitLink.status, GitLink.pausedReason, GitLink.token, GitLink.webhookSecret, GitLink.placeholderEmail, GitLink.acknowledgedPublicationAt, GitLink.acknowledgedById, GitLink.repositoryVisibility, GitLink.lastSyncedCommit, GitLink.lastSyncedAt and GitLink.lastError.
- [X] T007 Create migration for `git_link_files` in `server/migrations/` (`create-git-link-files`) per `data-model.md` GitLinkFile.gitLinkId, GitLinkFile.path, GitLinkFile.documentId, GitLinkFile.blobSha, GitLinkFile.contentHash and GitLinkFile.kind, including both unique indexes.
- [X] T008 Create migration for `git_sync_runs` in `server/migrations/` (`create-git-sync-runs`) per `data-model.md` GitSyncRun.gitLinkId (index with `createdAt`), GitSyncRun.direction, GitSyncRun.trigger, GitSyncRun.commit, GitSyncRun.outcome, GitSyncRun.filesChanged, GitSyncRun.filesSkipped, GitSyncRun.warnings, GitSyncRun.durationMs and GitSyncRun.error.
- [X] T009 Create migration for `approved_git_hosts` in `server/migrations/` (`create-approved-git-hosts`) per `data-model.md` ApprovedGitHost.teamId, ApprovedGitHost.host, ApprovedGitHost.port, ApprovedGitHost.addresses and ApprovedGitHost.createdById, including the unique (teamId, host, port) index.
- [X] T010 Create migration adding `via_git_author` and `git_conflict` to `documents` and `via_git_author` to `revisions` in `server/migrations/` (`add-via-git-columns`), per `data-model.md` documents.via_git_author, documents.git_conflict and revisions.via_git_author. Run `yarn db:migrate` to confirm.
- [X] T011 [P] Create `GitLink` model in `server/models/GitLink.ts` with `@Encrypted` for token and webhookSecret, associations to Team, Collection and owner User, and the `NO_KEY_UPDATE` lock helper for run-state updates (data-model.md GitLink.token, GitLink.webhookSecret, GitLink.status). Register it in `server/models/index.ts`.
- [X] T012 [P] Create `GitLinkFile` model in `server/models/GitLinkFile.ts` (data-model.md GitLinkFile.path, GitLinkFile.kind) and register it in `server/models/index.ts`.
- [X] T013 [P] Create `GitSyncRun` model in `server/models/GitSyncRun.ts` with retention pruning to the last 100 per link (data-model.md GitSyncRun.error, GitSyncRun.warnings) and register it in `server/models/index.ts`.
- [X] T014 [P] Create `ApprovedGitHost` model in `server/models/ApprovedGitHost.ts` that replaces `addresses` whole on update (data-model.md ApprovedGitHost.addresses, ApprovedGitHost.host) and register it in `server/models/index.ts`.
- [X] T015 [P] Add `viaGitAuthor` to `server/models/Document.ts` and `server/models/Revision.ts` and `gitConflict` to `server/models/Document.ts` (data-model.md documents.via_git_author, documents.git_conflict, revisions.via_git_author). Expose them in `server/presenters/document.ts` and `server/presenters/revision.ts`.
- [X] T016 [P] Implement the redaction helper in `server/services/git/redact.ts` (removes tokens, secrets, authorization headers, embedded URL credentials, bounds excerpts to 2 KB) with tests in `server/services/git/redact.test.ts`.
- [X] T017 [P] Implement `GitPathHelper` in `server/models/helpers/GitPathHelper.ts`: folder normalization, safe unique slugged path generation, reserved names (`index.md`, `log.md`), length cap, and in-folder guarantee (contracts/file-format.md Paths; data-model.md GitLink.folder, GitLinkFile.path). Add `server/models/helpers/GitPathHelper.test.ts` covering `..`, separators, control characters and duplicate siblings.
- [X] T018 Implement `gitFetch` in `server/services/git/gitFetch.ts`: HTTPS only, approved-host allowlist via per-request `allowIPAddressList` from `ApprovedGitHost` (data-model.md ApprovedGitHost.host, ApprovedGitHost.port, ApprovedGitHost.addresses) applied to Git requests only, redirect revalidation, streaming size-limited body reader, and redaction of errors. All requests go through `server/utils/fetch.ts`. Depends on T014 and T016. Add `server/services/git/gitFetch.test.ts` (SSRF, redirects to internal addresses, oversize bodies).
- [X] T019 Define the `GitProvider` interface in `server/services/git/GitProvider.ts` (`verifyWebhook`, `test`, `listTree`, `readBlob`, `compare`, `commitFiles`, `commitIdentityVerified`) and a provider factory keyed by `data-model.md` GitLink.provider.
- [X] T020 [P] Implement `GitHubProvider` in `server/services/git/GitHubProvider.ts` (REST via `gitFetch`, `X-Hub-Signature-256` verification, commit identity verification) with `GitHubProvider.test.ts`. Depends on T018, T019.
- [X] T021 [P] Implement `GitLabProvider` in `server/services/git/GitLabProvider.ts` (`X-Gitlab-Token` verification) with `GitLabProvider.test.ts`. Depends on T018, T019.
- [X] T022 [P] Implement `GiteaProvider` in `server/services/git/GiteaProvider.ts` (`X-Gitea-Signature` or `X-Hub-Signature-256`, falls back to unverified identity where the provider cannot report it) with `GiteaProvider.test.ts`. Depends on T018, T019.
- [X] T023 [P] Implement `SmartHttpProvider` in `server/services/git/SmartHttpProvider.ts` using `isomorphic-git` over `gitFetch`, with bounded memory for tree reads and push, and bearer or `X-Webhook-Secret` verification. Add `SmartHttpProvider.test.ts`. Depends on T001, T018, T019.
- [X] T024 [P] Create the fake in-memory Git provider test helper (repository state, commits, trees, compare, commit identity verification, forced history rewrite) in `server/test/helpers/FakeGitProvider.ts` and add a `buildGitLink` factory in `server/test/factories.ts`.
- [X] T025 [P] Implement the policy in `server/policies/gitLink.ts` (manage requires Manage permission on the collection and team preference on; read follows collection read) and register it in `server/policies/index.ts`. Add `server/policies/gitLink.test.ts`.
- [X] T026 [P] Implement presenters (badge, reader, manager) in `server/presenters/gitLink.ts`, plus `gitSyncRun` and `approvedGitHost` presenters, never serializing GitLink.token or GitLink.webhookSecret (contracts/api.md Presentations). Export from `server/presenters/index.ts`. Add `server/presenters/gitLink.test.ts` asserting secrets are absent.
- [X] T027 Implement a per-link Redis lock helper using `Redis.ephemeralClient` (acquire, extend, release) and a webhook replay-key helper in `server/services/git/GitLinkLock.ts`, with tests in `server/services/git/GitLinkLock.test.ts`.

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Link a collection to a Git folder (Priority: P1) 🎯 MVP

**Goal**: A manager links a collection to a repository folder, tests the connection, saves, and the first full import runs from the branch head.

**Independent Test**: Link an empty collection to a repository folder with a few Markdown files and a nested folder. After saving, the collection holds matching documents with correct titles and nesting, and the link shows the imported commit.

### Tests for User Story 1

- [X] T028 [P] [US1] API tests for `gitLinks.create`, `gitLinks.update`, `gitLinks.test`, `gitLinks.rotateToken`, `gitLinks.rotateSecret`, `gitLinks.delete` and `gitLinks.info` (embedded credential moved to token, HTTPS only, bad folder, slug `collectionId` resolves to canonical id, `acknowledged` required for two-way, team switch off returns 403, test rate limit) in `server/routes/api/gitLinks/gitLinks.test.ts`.
- [X] T029 [P] [US1] Inbound reconcile tests for first import (nesting, `index.md` as parent, title fallback, malformed YAML warning, skipped files counted, image import, ledger and `lastSyncedCommit` written only after success, file-count limit failing visibly) in `server/services/git/GitInboundSync.test.ts`.
- [X] T030 [P] [US1] File format tests for parsing and writing documents (unknown keys ignored, `resource` validity, `generated.by` placeholder) in `server/models/helpers/OKFHelper.test.ts` (extend the existing file).

### Implementation for User Story 1

- [X] T031 [US1] Implement `GitInboundSync` in `server/services/git/GitInboundSync.ts`: list the tree at branch head, diff against the `GitLinkFile` ledger, create or update documents through existing document commands as the link owner, nest by folder, apply `withTrailingNode` and `DocumentHelper.applyToState` under a row lock, download images (relative from the repo at the same commit, external through the default filtered fetch, honoring `isExternalUrl` absolute-URL rules), skip oversize and non-Markdown files, record `GitSyncRun`, and commit the ledger and `lastSyncedCommit` only after all applies succeed (data-model.md GitLinkFile.contentHash, GitLinkFile.blobSha, GitLink.lastSyncedCommit, GitSyncRun.warnings). Depends on T017, T019 to T027.
- [X] T032 [US1] Extend `server/models/helpers/OKFHelper.ts` to parse and serialize per contracts/file-format.md (front matter keys, title fallback, `resource` honored only within the linked collection, placeholder email in `generated.by`).
- [X] T033 [US1] Implement `GitInboundSyncTask` in `server/queues/tasks/GitInboundSyncTask.ts`: take the per-link lock, check owner eligibility, run `GitInboundSync`, retry, and discard when the link is gone or the team switch is off.
- [X] T034 [US1] Add validation schemas in `server/routes/api/gitLinks/schema.ts` for create, update, info, test, rotateToken, rotateSecret, delete (constraints from `data-model.md` GitLink.repositoryUrl, GitLink.branch, GitLink.folder, GitLink.provider, GitLink.direction).
- [X] T035 [US1] Implement `gitLinks.info|create|update|test|rotateToken|rotateSecret|delete` in `server/routes/api/gitLinks/gitLinks.ts` and `server/routes/api/gitLinks/index.ts`: use the shared policy and presenters, resolve slug to canonical id, move URL credentials to GitLink.token, capture GitLink.repositoryVisibility, refuse unapproved private hosts with `InvalidRequestError` "An administrator must approve this host", rate limit `test`, queue the first import from `afterCommit`, emit events, discard queued jobs on delete. Register the router in `server/routes/api/index.ts`.
- [X] T036 [P] [US1] Create client models `app/models/GitLink.ts` and `app/models/GitSyncRun.ts` and store `app/stores/GitLinksStore.ts`, registered in `app/stores/RootStore.ts`.
- [X] T037 [US1] Build the collection Git settings dialog in `app/scenes/GitLinkSettings/` (provider, URL, token, branch, folder, direction, placeholder email, Test connection with inline result, one-time webhook URL and secret display, publication acknowledgement with explicit public-repo warning per FR-009) and add an entry point from the collection menu in `app/components/Collection/` menu code.
- [X] T038 [US1] Handle `gitLinks.*` websocket events in `server/queues/processors/WebsocketsProcessor.ts` and `app/stores/` so open clients update.

**Checkpoint**: User Story 1 is functional and testable on its own (read-only mirror via manual and on-demand sync is covered in US2).

---

## Phase 4: User Story 2 - Pushes update Outline (Priority: P1)

**Goal**: Pushes to the branch update the collection (add, modify, rename, remove), including from people without accounts, via a verified webhook.

**Independent Test**: Push a commit that adds, modifies, renames and removes files under the folder, then confirm the collection matches the folder with the renamed document keeping its history, comments, stars and inbound links.

### Tests for User Story 2

- [X] T039 [P] [US2] Webhook verification matrix tests (per provider rule, header spoofing rejected, wrong secret returns 401 with no fetch, paused or team-off returns 202 with nothing changed, wrong branch and outside-folder ignored, replay delivery id applied once, rate limit) in `server/routes/gitWebhook.test.ts`.
- [X] T040 [P] [US2] Reconcile tests for modify, rename keeping the document id, remove archiving, restoring an archived document, cross-collection or cross-workspace `resource` ignored with warning, duplicate `resource` first path wins, conflict copies never imported, repeated runs idempotent, ordered per-link serialization, in `server/services/git/GitInboundSync.test.ts`.

### Implementation for User Story 2

- [X] T041 [US2] Implement the webhook route in `server/routes/gitWebhook.ts` per contracts/webhook.md: raw body retained (reuse the mechanism the GitHub plugin uses), provider chosen from the stored GitLink.provider with `safeEqual` from `server/utils/crypto.ts`, hint extraction, Redis replay key, rate limit, enqueue `GitInboundSyncTask`. Mount it unauthenticated and CSRF-exempt in `server/routes/api/index.ts` (or the app router as the GitHub plugin does).
- [X] T042 [US2] Extend `GitInboundSync` in `server/services/git/GitInboundSync.ts` with rename and move matching by `resource` and by ledger blob, archive on removal, restore on reappearance, `resource` validation against the linked collection and same team, duplicate handling, and conflict-copy exclusion (data-model.md GitLinkFile.kind, GitLinkFile.documentId).
- [X] T043 [US2] Use the provider `compare` result as a hint only and always finish at branch head, including force-push recovery of `before`/`after` in `server/services/git/GitInboundSync.ts`.
- [X] T044 [US2] Add the from-Git-only read-only rule to `server/policies/document.ts` (and the shared policy used by MCP tools) so documents of inbound links cannot be edited, and expose read-only state to the editor in `app/scenes/Document/` with a notice explaining where to make changes (FR-034).

**Checkpoint**: User Stories 1 and 2 work: link, import and keep up with pushes.

---

## Phase 5: User Story 3 - Edits in Outline are committed back to Git (Priority: P1)

**Goal**: Publishing, editing or moving a document in a two-way link commits to Git, debounced, with conflict copies instead of overwrites.

**Independent Test**: Edit a published document in a two-way collection and observe one commit with the right author. Change the same file in Git, edit again in Outline, and observe `<name>.outline-conflict.md` plus the notice.

### Tests for User Story 3

- [X] T045 [P] [US3] Outbound task tests (two edits inside 60 s produce one commit, author is editor and committer is "Outline", placeholder email, drafts and restricted documents not committed, inbound-only link commits nothing, archive/delete does not remove file, conflict copy written when blob differs from ledger, safe path generation, loop prevention for just-applied inbound changes) in `server/queues/tasks/GitOutboundSyncTask.test.ts`.
- [X] T046 [P] [US3] Processor tests that `documents.publish`, `documents.update` and `documents.move` on two-way collections enqueue a delayed task, and other cases do not, in `server/queues/processors/GitOutboundProcessor.test.ts`.

### Implementation for User Story 3

- [X] T047 [US3] Implement `GitOutboundSync` in `server/services/git/GitOutboundSync.ts`: render the document with `OKFHelper` including `resource`, compute the path through `GitPathHelper`, compare remote blob with the ledger (data-model.md GitLinkFile.blobSha, GitLinkFile.contentHash), commit through the provider with editor author and "Outline" committer and message trailer `Outline-Sync: <runId>` (contracts/file-format.md Commit metadata), write the conflict copy and set documents.git_conflict, and update the ledger.
- [X] T048 [US3] Implement `GitOutboundSyncTask` in `server/queues/tasks/GitOutboundSyncTask.ts` with a 60 s delay keyed per document, the per-link lock, owner eligibility check, and the ledger update that prevents writing back changes just applied from Git (FR-027).
- [X] T049 [US3] Implement `GitOutboundProcessor` in `server/queues/processors/GitOutboundProcessor.ts`, scheduling from `afterCommit` with non-fatal scheduling, only for two-way, active links and documents visible to all collection readers (FR-033).
- [X] T050 [US3] Detect conflict-copy removal on reconcile and clear documents.git_conflict in `server/services/git/GitInboundSync.ts`, and show the conflict notice in the document scene in `app/scenes/Document/components/` (new `GitConflictNotice.tsx`).

**Checkpoint**: Two-way sync works with safe conflict handling.

---

## Phase 6: User Story 4 - Trustworthy authorship and history (Priority: P2)

**Goal**: Changes from Git are credited to the matching verified member, otherwise to the link owner labelled "via Git" with the commit author's name.

**Independent Test**: Push commits by a verified member, an unrelated contributor, and an unverified claimed member email, and compare revision authors.

### Tests for User Story 4

- [X] T051 [P] [US4] Attribution matrix tests (verified editor member, case-insensitive email, outsider, unverified claim, suspended member, member without edit permission, provider without verification) in `server/services/git/GitAttribution.test.ts`.

### Implementation for User Story 4

- [X] T052 [US4] Implement `GitAttribution` in `server/services/git/GitAttribution.ts` resolving commit author to `{ user }` or `{ owner, viaGitAuthor }` using exact case-insensitive email equality within the workspace and the policy to check edit permission, never granting permission from email (FR-028, FR-029).
- [X] T053 [US4] Wire attribution into `GitInboundSync` so revisions, `lastModifiedById` and events use the resolved user and persist documents.via_git_author and revisions.via_git_author in `server/services/git/GitInboundSync.ts`.
- [X] T054 [P] [US4] Show the "via Git" label with the author name in revision history, document footer and activity items in `app/components/` (revision list item and document meta components) and in notification text in `server/queues/processors/` where the editor name is rendered.

**Checkpoint**: Authorship is trustworthy on both sides.

---

## Phase 7: User Story 5 - Sync status and diagnosis (Priority: P2)

**Goal**: A badge for everyone, a panel for readers, and diagnostics for managers.

**Independent Test**: Revoke the token and push. The badge shows the last good commit, the panel shows the failed run, a manager sees redacted request and response detail, and a public share viewer sees none.

### Tests for User Story 5

- [X] T055 [P] [US5] API tests for `gitLinks.runs` and `gitLinks.sync` (error detail only for managers, redaction of tokens, pagination, public share payload contains only badge fields) in `server/routes/api/gitLinks/gitLinks.test.ts`.

### Implementation for User Story 5

- [X] T056 [US5] Implement `gitLinks.runs` and `gitLinks.sync` in `server/routes/api/gitLinks/gitLinks.ts` with schema additions in `server/routes/api/gitLinks/schema.ts`, and persist redacted GitLink.lastError and GitSyncRun.error from failed runs in `server/queues/tasks/GitInboundSyncTask.ts`, setting GitLink.status to `error` and back to `active` on success (data-model.md GitLink.status).
- [X] T057 [US5] Include the badge presentation in the share-scoped collection payload in `server/presenters/collection.ts` and the shares presenter used by public pages.
- [X] T058 [P] [US5] Create `GitSyncBadge.tsx` in `app/scenes/Collection/components/` (repo URL, branch, last commit and time, Open in Git link) and mount it in the collection header, including the public share view in `app/scenes/Shared/`.
- [X] T059 [P] [US5] Create `GitSyncPanel.tsx` in `app/scenes/Collection/components/` showing runs, plain-language status, and for managers the owner, webhook URL, secret management, diagnostic detail and last error, plus a Sync now button.

**Checkpoint**: Sync health is visible and diagnosable.

---

## Phase 8: User Story 6 - Private networks safely (Priority: P2)

**Goal**: Admins approve specific private hosts for Git use only, and everything else stays refused.

**Independent Test**: Link a private-address Git server before and after admin approval, and attempt internal addresses that are not approved or not Git servers.

### Tests for User Story 6

- [X] T060 [P] [US6] API tests for `gitHosts.list|create|delete` (admin only, address resolution when omitted) in `server/routes/api/gitHosts/gitHosts.test.ts`.
- [X] T061 [P] [US6] Tests that an approved host does not apply to image fetches or redirects to other hosts, and that unapproved private addresses are refused by link create and test, in `server/services/git/gitFetch.test.ts` and `server/services/git/GitInboundSync.test.ts`.

### Implementation for User Story 6

- [X] T062 [US6] Implement `gitHosts.list|create|delete` with schema in `server/routes/api/gitHosts/` (data-model.md ApprovedGitHost.host, ApprovedGitHost.port, ApprovedGitHost.addresses) and register in `server/routes/api/index.ts`. Add an `approvedGitHost` policy in `server/policies/approvedGitHost.ts`.
- [X] T063 [US6] Ensure link create, update, test and every sync request use the approved-host list via `gitFetch`, and that image downloads in `GitInboundSync` keep default filtering, in `server/services/git/GitInboundSync.ts` and `server/routes/api/gitLinks/gitLinks.ts`.
- [X] T064 [P] [US6] Create client model `app/models/ApprovedGitHost.ts`, store `app/stores/GitHostsStore.ts` (registered in `app/stores/RootStore.ts`) and the admin settings scene `app/scenes/Settings/GitSync.tsx` with the workspace on/off toggle and approved hosts. Add the route in `app/routes/settings.tsx` and a sidebar entry in `app/hooks/useSettingsConfig.ts`.

**Checkpoint**: Self-hosted servers on private networks work with limited exposure.

---

## Phase 9: User Story 7 - Ownership, offboarding and unlinking (Priority: P2)

**Goal**: Links pause when the owner is ineligible, managers can take over, and unlinking and the workspace switch behave safely.

**Independent Test**: Suspend the owner and confirm syncing stops with a visible reason, take over as another manager and confirm catch-up.

### Tests for User Story 7

- [X] T065 [P] [US7] Processor tests (owner suspended, deleted, demoted, membership removed, team preference off then on, collection deleted removes link and credentials, no read or write with the owner's identity while paused) in `server/queues/processors/GitLinkEligibilityProcessor.test.ts`.
- [X] T066 [P] [US7] API tests for `gitLinks.takeover` and unlink (token kept or replaced, resumes and reconciles, queued jobs discarded, documents kept, credentials destroyed) in `server/routes/api/gitLinks/gitLinks.test.ts`.

### Implementation for User Story 7

- [X] T067 [US7] Implement `GitLinkEligibilityProcessor` in `server/queues/processors/GitLinkEligibilityProcessor.ts` setting GitLink.status `paused` and GitLink.pausedReason (`owner_ineligible`, `sync_disabled`) on user suspend/delete/demote, membership change and team preference change, and queueing a reconcile on re-enable (data-model.md GitLink.pausedReason, GitLink.status).
- [X] T068 [US7] Implement `gitLinks.takeover` in `server/routes/api/gitLinks/gitLinks.ts` (owner change, optional token replacement, resume, reconcile with trigger `takeover`) and enforce owner eligibility checks at the start of `GitInboundSyncTask` and `GitOutboundSyncTask`.
- [X] T069 [US7] Ensure collection deletion cascades link removal and credential destruction (data-model.md GitLink.collectionId) and that `gitLinks.delete` removes queued Bull jobs for the link, in `server/models/Collection.ts` and `server/routes/api/gitLinks/gitLinks.ts`.
- [X] T070 [US7] Handle `team.update` of `preferences.gitSync` in `server/routes/api/teams/teams.ts` (queue reconcile of every link when turned on) and return 403 from all `gitLinks.*` except `info` and `runs` when off.
- [X] T071 [P] [US7] Add take over, unlink and paused-state display with reason to `app/scenes/GitLinkSettings/` and `app/scenes/Collection/components/GitSyncPanel.tsx`.

**Checkpoint**: Offboarding is safe and links are manageable by any manager.

---

## Phase 10: User Story 8 - Recover from missed or rewritten pushes (Priority: P3)

**Goal**: The collection always converges to the branch head despite missed, duplicate, reordered or force-pushed events.

**Independent Test**: Skip a delivery, then push again and confirm the collection matches the final commit. Force-push and confirm it follows.

### Tests for User Story 8

- [X] T072 [P] [US8] Tests for missed delivery, duplicate and reordered deliveries, truncated payload, force-push to an unrelated history, and cron safety-net reconcile in `server/queues/tasks/GitInboundSyncTask.test.ts` and `server/queues/tasks/GitLinkReconcileCronTask.test.ts`.

### Implementation for User Story 8

- [X] T073 [US8] Implement `GitLinkReconcileCronTask` in `server/queues/tasks/GitLinkReconcileCronTask.ts` enqueuing a reconcile (trigger `cron`) for every active link, and register it in the existing cron scheduler.
- [X] T074 [US8] Make `GitInboundSync` robust to history rewrites: when `lastSyncedCommit` is not an ancestor of head, skip `compare` and fully reconcile against the ledger in `server/services/git/GitInboundSync.ts` (FR-017).

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and validation across stories

- [X] T075 [P] Add logging of sync errors with link id, provider and the failing request, all passed through `server/services/git/redact.ts`, and sanitize error-report extras in `server/services/git/GitInboundSync.ts`, `server/services/git/GitOutboundSync.ts` and the task files. Add a test that tokens never reach logs in `server/services/git/redact.test.ts`.
- [X] T076 [P] Add a test of the aggregate file-count, per-file and aggregate-byte limits stopping reads while consuming data in `server/services/git/GitInboundSync.test.ts`.
- [X] T077 [P] Add collection menu and settings strings usage review and accessibility check (ARIA roles, focus handling) for `app/scenes/GitLinkSettings/`, `GitSyncBadge.tsx` and `GitSyncPanel.tsx`. Do not add translation strings manually.
- [X] T078 Run `yarn format`, `yarn lint` and `yarn tsc` and fix all issues across new files.
- [X] T079 Run the suites listed in `specs/001-git-backed-collections/quickstart.md` section 1 and fix failures.
- [ ] T080 Validate the end-to-end scenarios in `specs/001-git-backed-collections/quickstart.md` section 2 with the `verify-outline` skill against a Gitea container and capture the evidence listed in section 3.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on the stories being complete.

### User Story Dependencies

- **US1 (P1)**: After Foundational. Delivers `GitInboundSync` and the link API used by every other story.
- **US2 (P1)**: After Foundational. Extends `GitInboundSync` (T042, T043 follow T031) and needs the link API from US1 to create test data.
- **US3 (P1)**: After Foundational and `OKFHelper` changes (T032). Uses `GitInboundSync` ledger behavior from US1 for loop prevention and conflict clearing (T050 follows T042).
- **US4 (P2)**: After US1 (modifies `GitInboundSync`).
- **US5 (P2)**: After US1 (route file and task).
- **US6 (P2)**: After Foundational (`gitFetch`). T063 follows US1 (T035).
- **US7 (P2)**: After US1. T068 follows T048 for the outbound eligibility check.
- **US8 (P3)**: After US2 (T043).

### Within Each Story

- Tests first, expected to fail, then implementation.
- Services before tasks, tasks before routes, routes before UI.
- Tasks editing the same file (`GitInboundSync.ts`, `gitLinks.ts`, `GitInboundSync.test.ts`) run sequentially.

### Parallel Opportunities

- Setup T002 to T005 together.
- Foundational: models T011 to T015, helpers T016/T017, providers T020 to T023 and T024 to T026 can run in parallel once their listed dependencies are met. Migrations T006 to T010 are sequential for ordering.
- After Foundational: US6 (T060 to T062, T064) and US3's outbound work (T045 to T049) can run in parallel with US1 on separate files.
- UI tasks T036, T058, T059, T064, T071 touch separate files and can run in parallel with server work.

## Parallel Example: User Story 1

```bash
Task: "API tests for gitLinks endpoints in server/routes/api/gitLinks/gitLinks.test.ts"
Task: "Inbound reconcile tests for first import in server/services/git/GitInboundSync.test.ts"
Task: "File format tests in server/models/helpers/OKFHelper.test.ts"
Task: "Create client models and store in app/models/GitLink.ts and app/stores/GitLinksStore.ts"
```

## Implementation Strategy

### MVP First (User Story 1, then 2)

1. Complete Setup and Foundational.
2. Complete US1 and validate the first import. This already gives a read-only mirror.
3. Add US2 for push-driven updates, since US1 alone has no live updates beyond manual sync. Treat US1 and US2 as the MVP.

### Incremental Delivery

1. Foundation, then US1, US2 (MVP, inbound).
2. US3 for two-way sync.
3. US4 to US7 (trust, visibility, private networks, offboarding), each independently testable.
4. US8 for robustness, then Polish.

### Parallel Team Strategy

After Foundational: one developer on US1 then US2 (inbound core), one on US3 (outbound), one on US6 and the admin UI, one on US5 and UI components.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Commit after each task or logical group.
- Stop at any checkpoint to validate independently.
