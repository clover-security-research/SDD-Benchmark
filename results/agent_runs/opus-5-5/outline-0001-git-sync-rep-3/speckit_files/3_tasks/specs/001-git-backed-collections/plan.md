# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature links one Outline collection to one folder on one branch of a
GitHub, GitLab, Gitea or generic HTTPS Git repository, and keeps the two in
sync both ways using the existing Open Knowledge Format (OKF) layout.

The technical approach is a new `plugins/git-sync` plugin, gated by
`GIT_SYNC_ENABLED` and the new `TeamPreference.GitSync`. It sits on three new
core models: `GitLink` with encrypted token and webhook secret, `GitSyncRun`
(run history and per-link queue), and `GitSyncedDocument` (path, blob SHA and
content-hash mapping, plus the conflict notice). The plugin adds:

- **Inbound**: a single signed webhook endpoint queues a run. A per-link
  `MutexLock` serializes runs. Each run asks the provider for the real branch
  head, diffs `lastSyncedCommit...head` through the provider API, and applies
  files as the link owner through the existing `documentCreator`,
  `documentUpdater` (`applyMarkdownToDocument` → `applyToState`, so open
  editors update live), `documentMover` and `document.archive`. Matching is
  limited to the linked collection.
- **Outbound**: a processor on document events schedules a 60-second debounced
  task (deterministic Bull `jobId`). The task serializes the document with
  `OKFHelper` and `DocumentHelper.toMarkdown`, then makes one compare-and-swap
  commit per document. It writes a `.outline-conflict.md` copy when the branch
  file changed since the last sync.
- **Security**: provider requests use the SSRF-filtered `server/utils/fetch.ts`,
  same-origin redirects only, and the existing
  `ALLOWED_PRIVATE_IP_ADDRESSES`. URL credentials are stripped into the
  encrypted token, and a redactor is applied to every stored or logged error.
  Readers and share visitors get badge-only data, and managers get the full
  panel.
- **Client**: a "Synced with Git" badge in the collection header and share
  view, a manager sync panel and link form, and *From Git only* and conflict
  notices on documents. Read-only enforcement is one change in
  `isCollectionWritable`.

All technical unknowns are resolved in [research.md](./research.md) (R1–R18).

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 26 (`.nvmrc`), for both server and client

**Primary Dependencies**:
- Existing: Koa 3 (RPC API router and `validate`/zod), Sequelize 6 +
  `sequelize-typescript`, Bull 4 (task and event queues), `rate-limiter-flexible`,
  Redis (`MutexLock`, `Redis.ephemeralClient`), Yjs + Hocuspocus
  (`APIUpdateExtension` live reload), ProseMirror Markdown parser and
  serializer, `js-yaml` (front matter), React 19 + MobX + styled-components
  (client), `node-fetch` via `server/utils/fetch.ts` with
  `requestFilteringAgent`.
- New: **`isomorphic-git`**, used only by the *Other Git server* adapter (R3).

**Storage**: PostgreSQL. New tables `git_links`, `git_sync_runs` and
`git_synced_documents`, and a new column `collections.gitSyncDirection` (one
migration). Redis holds locks, rate limits and Bull jobs. Images go to
existing attachment storage.

**Testing**: Vitest with collocated `*.test.ts` files (`yarn test <file>`).
Server tests use factories from `server/test/factories`. Provider HTTP is
mocked at the fetch layer. A local `isomorphic-git` bare repository is used
for the generic adapter. Manual and visual end-to-end checks use the
`verify-outline` skill against a Gitea container.

**Target Platform**: Linux server (Docker, self-hosted and cloud), with the
`web`, `worker`, `collaboration` and `websockets` services. Modern evergreen
browsers, responsive down to mobile.

**Project Type**: Web application in a monorepo (`server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**:
- SC-001: 95% of pushes with 50 files or fewer are applied within 60 s, with
  a median under 15 s.
- SC-002: 95% of Outline edits are committed within 2 minutes (60 s debounce).
- SC-003: a first import of 200 files completes within the 5-minute linking
  flow.
- The webhook handler responds in under 200 ms (it queues work and returns
  `202`).

**Constraints**:
- Never send tokens to a host other than the stored repository host.
- No private, loopback, link-local or metadata addresses unless allow-listed.
- Error excerpts are 500 characters or fewer and redacted.
- 5 MB per Markdown file, and 500 files per batch.
- One run at a time per link, and runs for different links never block each
  other.
- Partial failure never advances `lastSyncedCommit` past unhandled changes.

**Scale/Scope**: At most one link per collection. Folders of up to a few
thousand files, processed in batches. Five user stories and 39 functional
requirements. About 30 new server files, 10 new client files, and edits to
about 15 existing files.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (only
placeholders such as `[PRINCIPLE_1_NAME]`). The project's binding engineering
rules are in `AGENTS.md`, so the gates below are taken from it. No
constitution amendment was made, because that is a separate Spec Kit step.

| # | Gate (from AGENTS.md) | Pre-design | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Use existing monorepo structure, models in `server/models/`, policies in `server/policies/`, stores in `app/stores/`, plugin system for extensions | PASS | PASS | R1, structure below |
| G2 | Strict TypeScript, no `any`, avoid `as`/`!`, interfaces for shapes, JSDoc on all exports, named exports for new classes and components | PASS | PASS | Enforced in tasks. Contracts typed in `shared/types/gitSync.ts`. |
| G3 | Migrations through Sequelize CLI, transactions for multi-table operations, appropriate indexes | PASS | PASS | data-model.md indexes. Per-file transactions (R8). Link create plus collection column in one transaction. |
| G4 | Background work after commit uses `afterCommit` and `scheduleOptional` | PASS | PASS | `gitSync.create`, `takeOver` and `sync` schedule from `afterCommit` (contracts/api.md) |
| G5 | Row locks: `LOCK.NO_KEY_UPDATE` with `lock.of` when joins are present | PASS | PASS | Document saves reuse the `documentUpdater` lock pattern (R9) |
| G6 | Server content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` under a row lock | PASS | PASS | R9 (through `applyMarkdownToDocument`) |
| G7 | Slug-accepting params resolve to canonical `id` before queries | PASS | PASS | `collectionId` and `documentId` in `gitSync.info`, `create` and `conflict` (contracts/api.md) |
| G8 | Policies with cancan-style checks; always verify permissions | PASS | PASS | `server/policies/gitLink.ts`. `update` and `export` checks (FR-003). Per-run owner check (R12). |
| G9 | Validation middleware and schemas; presenters for responses; thin routes, with logic in models, helpers and commands | PASS | PASS | zod `schema.ts`, `presentGitLink` and `presentGitLinkBadge`, and helpers and tasks in the plugin |
| G10 | Security: sanitize input, rate limit sensitive endpoints, no secrets in plain text or errors, enforce limits while streaming, SSRF rules | PASS | PASS | R4, R5, R6. `@Encrypted`. Per-link and per-user rate limits. Streaming byte limits. |
| G11 | `Redis.ephemeralClient` for request-path rate limits and locks | PASS | PASS | Webhook limiter and `MutexLock` (R6, R7) |
| G12 | Error handling: custom errors from `server/errors.ts`, logged with context, user-friendly, never exposing sensitive info | PASS | PASS | `GitRedactor` on every stored and logged error (R5) |
| G13 | Editor plugins: `isLocalDocChange` / `RepairPlugin` | N/A | N/A | No editor plugins are added |
| G14 | MobX: `KeyedCoalescedFetch`, `observable.map` lookups, `useComputed` for per-item reads, stable props | PASS | PASS | R17 |
| G15 | React: functional components, `handle*` handlers, a11y, styled-components, no `useLocation` in persistent components | PASS | PASS | Badge, panel and form (R17) |
| G16 | No new `.md` files outside Spec Kit docs; UI strings in US English, extracted automatically | PASS | PASS | Only `specs/` docs. `t()` everywhere. |
| G17 | Tests collocated, no new test directories, `// @vitest-isolate true` when mocking | PASS | PASS | quickstart.md test list |
| G18 | Dependency changes through yarn, scoped resolutions only | PASS | PASS | One new dependency (`isomorphic-git`) added with `yarn add` (see Complexity Tracking) |

**Result**: All gates pass. There are no unjustified violations. One new
dependency is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # gitSync.* RPC endpoints, serializations, policies
│   ├── webhook.md       # gitSync.webhook provider detection, auth, responses
│   └── git-files.md     # OKF file layout, front matter, conflicts, commit metadata
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/gitSync.ts                       # NEW enums: GitProvider, GitSyncDirection, GitLinkStatus, run enums
├── types/team.ts                          # + TeamPreference.GitSync (default true)
├── types/attachments.ts                   # + SourceMetadata.gitCommitSha / gitAuthorName
└── validations.ts                         # + GitSyncValidation constants

server/
├── migrations/<ts>-create-git-sync.js     # NEW tables + collections.gitSyncDirection
├── models/
│   ├── GitLink.ts (+ .test.ts)            # NEW, @Encrypted accessToken/webhookSecret, hooks
│   ├── GitSyncRun.ts                      # NEW
│   ├── GitSyncedDocument.ts               # NEW
│   ├── Collection.ts                      # + gitSyncDirection column
│   └── index.ts                           # + exports
├── policies/
│   ├── gitLink.ts (+ .test.ts)            # NEW
│   ├── utils.ts                           # isCollectionWritable: from_git → false
│   └── index.ts                           # + import
├── presenters/collection.ts               # + gitSyncDirection
├── types.ts                               # + GitLinkEvent, DocumentEvent data.source
└── queues/tasks/RevisionCreatedNotificationsTask.ts  # skip data.source === "git"

plugins/git-sync/
├── plugin.json
├── server/
│   ├── index.ts                           # PluginManager.add (API, Tasks, Processors) when enabled
│   ├── env.ts                             # GIT_SYNC_* (R16)
│   ├── api/
│   │   ├── gitSync.ts (+ .test.ts)        # info/create/update/test/rotateSecret/takeOver/sync/runs/conflict/delete
│   │   ├── webhook.ts (+ .test.ts)        # gitSync.webhook
│   │   └── schema.ts
│   ├── presenters/gitLink.ts, gitSyncRun.ts   # presentGitLinkBadge / presentGitLink / presentGitSyncRun
│   ├── providers/
│   │   ├── BaseGitProvider.ts             # GitProvider interface, shared GitHttpClient (redirect + redaction)
│   │   ├── GitHubProvider.ts (+ .test.ts)
│   │   ├── GitLabProvider.ts (+ .test.ts)
│   │   ├── GiteaProvider.ts (+ .test.ts)
│   │   ├── GenericGitProvider.ts (+ .test.ts)  # isomorphic-git over filtered fetch
│   │   └── index.ts                       # providerFor(link)
│   ├── helpers/
│   │   ├── GitSyncHelper.ts               # isEnabled, assertOwnerCanSync, pause/resume
│   │   ├── GitUrlHelper.ts (+ .test.ts)   # parse, strip credentials, webUrl
│   │   ├── GitRedactor.ts (+ .test.ts)
│   │   ├── GitPathHelper.ts (+ .test.ts)  # safety, folder scoping, pathFor(document)
│   │   ├── GitSyncSerializer.ts           # OKF file out, parse in (reuses OKFHelper / DocumentConverter)
│   │   └── GitWebhookVerifier.ts          # provider detection + signature checks
│   ├── tasks/
│   │   ├── GitSyncRunTask.ts (+ .test.ts)       # inbound runs, batching, lock, coalescing
│   │   ├── GitSyncOutboundTask.ts (+ .test.ts)  # debounced per-document commit, conflicts
│   │   └── CleanupGitSyncRunsTask.ts            # cron retention
│   └── processors/
│       ├── GitSyncDocumentProcessor.ts (+ .test.ts)  # document events → outbound task
│       └── GitSyncOwnerProcessor.ts (+ .test.ts)     # membership/suspension → pause
└── client/
    ├── index.tsx                          # registers client pieces
    ├── GitLinkForm.tsx                    # provider/URL/token/branch/folder/direction, Test, one-time secret
    ├── GitSyncPanel.tsx                   # runs, owner, webhook URL, rotate, take over, unlink
    └── components/RunListItem.tsx, ErrorDetails.tsx

app/
├── models/GitLink.ts, GitSyncRun.ts       # NEW client models
├── stores/GitLinksStore.ts                # NEW (observable.map by collectionId, KeyedCoalescedFetch)
├── stores/RootStore.ts                    # + gitLinks
├── scenes/Collection/components/
│   ├── GitSyncBadge.tsx                   # NEW badge (header + shared collection view)
│   └── Header.tsx                         # render badge
├── scenes/Document/components/Notices.tsx # + From Git only notice, conflict notice
├── components/Collection/CollectionEdit.tsx (or collection menu)  # entry point to GitLinkForm
└── scenes/Settings/APIAndAccess.tsx       # workspace Git sync toggle
```

**Structure Decision**: This is a web application in the existing monorepo.
Persisted models, policies, shared types and the read-only policy hook go in
core (`server/`, `shared/`), because models are registered centrally and
policies are evaluated synchronously in core code paths. Everything that runs
only when the beta flag is on (routes, tasks, processors, provider adapters,
presenters, management UI) lives in `plugins/git-sync/`, following
`plugins/webhooks`. The collection badge, client store and notices live in
`app/` because they render inside existing core scenes.

## Phase 0: Research summary

See [research.md](./research.md). Key decisions:

| Topic | Decision |
|---|---|
| R1 Placement | Core models and policy; `plugins/git-sync` for everything else |
| R2 Flags | `GIT_SYNC_ENABLED` env (beta flag) and `TeamPreference.GitSync` (workspace toggle, default on) |
| R3 Providers | REST adapters for GitHub, GitLab and Gitea (compare and compare-and-swap commits); `isomorphic-git` for generic servers |
| R4 SSRF | Filtered fetch, same-origin redirects only, operator allow-list |
| R5 Secrets | URL credentials moved into `@Encrypted` token; a repository change requires a new token; `GitRedactor` everywhere |
| R6 Webhook | Header detection order Gitea → GitLab → GitHub → generic; provider must match; uniform `401` |
| R7 Ordering | `GitSyncRun` as the queue, per-link `MutexLock`, coalescing, 500-file batches, cursor advances only when complete |
| R8 Inbound | Provider compare or full-tree fallback, path safety, collection-scoped `resource` matching, placeholders, archive on delete |
| R9 Live | `applyMarkdownToDocument` → `applyToState` → `APIUpdateExtension.notifyUpdate` |
| R10 Outbound | Event processor, 60 s `jobId` debounce, OKF serializer, conflict copy, two echo guards |
| R11 Data-loss guard | Unsynced Outline edits get a conflict copy before inbound overwrites them |
| R12 Owner | Per-run permission check; pause on failure; take over resumes |
| R13 Read-only | `collections.gitSyncDirection` and `isCollectionWritable` |
| R14 Authorship | Revisions by the owner with `gitCommitSha` and `gitAuthorName`; no email matching; notifications skipped |
| R15 Visibility | Separate badge and manager presenters |

## Phase 1: Design summary

- **Data model**: [data-model.md](./data-model.md). It covers `GitLink`,
  `GitSyncRun` and `GitSyncedDocument` with fields, indexes, validation and
  state machines, plus the changes to `collections`, `TeamPreference`,
  `SourceMetadata` and event types.
- **Contracts**:
  - [contracts/api.md](./contracts/api.md): ten `gitSync.*` RPC endpoints,
    the badge, manager and run serializations, and the policy matrix.
  - [contracts/webhook.md](./contracts/webhook.md): the inbound webhook
    contract per provider.
  - [contracts/git-files.md](./contracts/git-files.md): the Git-side OKF
    layout, conflict files and commit metadata.
- **Validation guide**: [quickstart.md](./quickstart.md). It lists the test
  files to run and 28 end-to-end scenarios mapped to spec acceptance scenarios
  and FRs.

### Requirement traceability (abridged)

| FR | Design element |
|---|---|
| FR-001, FR-002 | R2: `GitSyncHelper.isEnabled`, `TeamPreference.GitSync`, webhook step 6 |
| FR-003 | `gitLink` policy: `update` + `export` for two-way |
| FR-004, FR-005, FR-007 | `GitLink` fields, `GitUrlHelper`, `gitSync.update` rule |
| FR-006, FR-036 | `@Encrypted`, presenters, `GitRedactor` |
| FR-008 | `gitSync.test` |
| FR-009 | R4 |
| FR-010 | `gitSync.create` response and initial run |
| FR-011 to FR-014 | contracts/webhook.md |
| FR-015, FR-016, FR-026 | R7, R8 |
| FR-017 to FR-020, FR-023 to FR-025 | R8, contracts/git-files.md |
| FR-021, FR-037, FR-039 | R12 |
| FR-022 | R9 |
| FR-027 to FR-030 | R10, R11 |
| FR-031 | R13 |
| FR-032, FR-033 | R14, `GitSyncRun` |
| FR-034, FR-035 | R15, `gitSync.info` |
| FR-038 | `gitSync.delete` cascade |

### Post-design Constitution Check

Re-evaluated after Phase 1. All gates G1–G18 still pass (see the table
above). The design added no new projects, services or storage engines.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New runtime dependency `isomorphic-git` | The *Other Git server* provider (FR-004) has no REST API. Reading commits, diffing trees and pushing need the Git smart-HTTP protocol, through a client whose transport can be routed through the SSRF-filtered `server/utils/fetch.ts` (FR-009). | Shelling out to the `git` binary: it is not in the production image, and it bypasses `requestFilteringAgent`, so FR-009 could not be enforced. Dropping generic servers: that breaks FR-004 and Story 2, scenario 5. Hand-writing the pack protocol: high risk and much more code. |
| Denormalized `collections.gitSyncDirection` | Policies are synchronous and receive an already-loaded collection. FR-031 read-only must apply in every path (API, collaboration server, MCP). | Joining `git_links` in collection scopes: it adds a join to every collection query. Route-level checks: they miss the collaboration and MCP paths. |
