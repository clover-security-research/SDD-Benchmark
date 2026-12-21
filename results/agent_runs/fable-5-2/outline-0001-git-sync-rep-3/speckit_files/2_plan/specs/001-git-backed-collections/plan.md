# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A collection manager links a collection to one folder on one branch of a Git repository. Pushes update the collection's documents; on two-way links, edits in Outline are committed back. Files are OKF (Markdown with front matter).

Technical approach, with reasons in [research.md](./research.md):

- A new plugin, `plugins/gitsync`, holds the API routes, the webhook route, the processors and the tasks, in the same way `plugins/webhooks` does. Models, migrations, policies, presenters, shared types and client code go in the core directories, as they do for webhooks.
- Git access uses the smart HTTP protocol through `isomorphic-git`, with every request sent through `server/utils/fetch.ts` so the existing private-address filtering applies, and with the token attached only for the stored repository's origin.
- A push notification is an authenticated trigger. What changed is found by comparing the commit's tree with a stored manifest of paths and blob identifiers, which makes repeated, replayed and truncated notifications harmless.
- Each link's runs are rows in `git_sync_runs`, processed in order under a per-link Redis lock.
- Every document read and write made for a link is scoped to the link's workspace and collection, and the link owner's standing (active, Manage on the collection) is checked whenever the link is about to act.
- Secrets are in a separate encrypted table and have no presenter field; three presenters serve public visitors, readers and managers.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22 or later, for server, client and shared code

**Primary Dependencies**: Koa 3, Sequelize 6 (`sequelize-typescript`), Bull 4, Zod 4, React 19, MobX 6, styled-components, Yjs/Hocuspocus, `js-yaml`, `node-fetch` behind `server/utils/fetch.ts`. New: `isomorphic-git` (1.x, pinned at install)

**Storage**: PostgreSQL (four new tables, one new column on `collections`); Redis for the per-link lock, the outbound debounce key and rate limits; the existing file storage for image attachments; a temporary directory per sync run for the fetched repository

**Testing**: Vitest, collocated `*.test.ts` files; server tests that use `vi.mock` start with `// @vitest-isolate true`. The Git server is replaced in tests by a local bare repository served through a mocked transport HTTP client

**Target Platform**: Linux server (self-hosted and cloud); responsive web client

**Project Type**: Web application in a monorepo: `server/`, `app/`, `shared/`, `plugins/`

**Performance Goals**: Half of pushes visible in Outline within 15 seconds and 95% within 60 seconds (SC-002); 95% of Outline edits committed within 2 minutes (SC-003); both sides equal within 1 minute of the last change (SC-004)

**Constraints**: All outbound requests go through the request-filtering agent, including redirects (FR-009); the access token is never returned, logged or sent to another origin (FR-007, FR-012); one run at a time per link, in order (FR-020); at most one commit per document per 60 seconds (FR-031); limits as listed in research.md R15

**Scale/Scope**: Up to 5,000 Markdown files in a first import and 1,000 changed files per push; 250 MB read per fetch; one link per collection; 50 runs kept per link. About 20 new server modules, 4 models, 5 migrations, 9 API routes, 1 webhook route, 1 client store and about 8 client components

No item is left as NEEDS CLARIFICATION. Decisions that a human should confirm are listed under "Open items" in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's `AGENTS.md`, which is the binding set of rules for this codebase.

| Gate (from `AGENTS.md`) | How the design meets it | Status |
|---|---|---|
| Existing structure and stack; yarn for dependencies | Plugin plus core directories, as `plugins/webhooks` does. One dependency added with yarn. | Pass |
| No new Markdown files | Only Spec Kit's own documents under `specs/`, which the instructions for this step exempt. No other `.md` file is planned. | Pass |
| Thin routes, Zod validation, presenters, policies checked on every access | Routes validate with schemas, authorize with `can(user, "update" \| "read", collection)`, and return one of three presenters. Logic is in models and in `plugins/gitsync/server/sync`. | Pass |
| Slug parameters: use the loaded model's `id` afterwards | `collectionId` may be a slug; all later queries and stored keys use `collection.id`. A test covers slug input. | Pass |
| Credential-management routes limited to `AuthenticationType.APP` | Applied to every route that creates, changes, takes over, deletes, tests, or reveals or rotates a secret. | Pass |
| Rate limits on sensitive endpoints | Test, create, secret reveal, info and the webhook are rate limited. | Pass |
| Secrets not stored in plain text; nothing sensitive in errors or logs | `@Encrypted` and `@SkipChangeset` columns; error records sanitized when written; log sanitization unchanged and relied on only as a second layer. | Pass |
| Untrusted responses: enforce limits while consuming | The transport counts bytes while streaming and aborts at the limit; the webhook body limit is checked before parsing. | Pass |
| Transactions for multi-table work; background work scheduled from `afterCommit`, non-fatally | Link create, update and delete each run in one transaction with the `collections` column; runs are queued after commit. | Pass |
| Row locks: `NO_KEY_UPDATE` with `lock.of` | Document writes go through `documentUpdater`, which already does this. | Pass |
| Replacing content on the server: `withTrailingNode`, `applyToState`, state read under a lock held through the save | Inbound applies Markdown through `documentUpdater` and `DocumentHelper.applyMarkdownToDocument`, which do exactly this; open editors are told through the existing `APIUpdateExtension`. | Pass |
| Bulk changes that drive authorization or WebSocket processing: per-item, with request context | Each document is created, updated, moved or archived by its own command call with a context, so each emits its usual event. | Pass |
| Account linking by email: exact, case-insensitive, within the workspace | Commit author matching follows this rule and gives display attribution only. | Pass |
| Locks and request-path caches on `Redis.ephemeralClient` | The debounce key and webhook rate limit use it; the per-link lock uses `MutexLock`, the documented choice for routines with network calls. | Pass |
| Client: MobX store in `app/stores/`, stable props, no `useLocation` in mounted layout, `useComputed` for per-item checks | `GitLinksStore` with `KeyedCoalescedFetch`; the badge and the document conflict notice each read one derived value. | Pass |
| Tests collocated; no new test directories; JSDoc on exported members; no `any`; named exports | Followed throughout; the test list is in quickstart.md. | Pass |

**Result before Phase 0**: pass, no violations to justify.

**Result after Phase 1**: pass. The design added one column to `collections` and extended two shared types; neither conflicts with a gate.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── webhook.md
│   └── repository-format.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/gitsync/
├── plugin.json
└── server/
    ├── index.ts                         # registers API, processors, tasks, email templates
    ├── env.ts                           # GIT_SYNC_ENABLED
    ├── api/
    │   ├── gitLinks.ts                  # gitLinks.* and gitSyncRuns.list
    │   ├── webhooks.ts                  # gitSync.webhooks
    │   ├── schema.ts                    # Zod schemas, URL credential splitting
    │   ├── gitLinks.test.ts
    │   └── webhooks.test.ts
    ├── git/
    │   ├── GitTransport.ts              # isomorphic-git wrapper: test, fetch, tree, log, commit, push
    │   ├── httpClient.ts                # origin-bound auth, manual redirects, byte limit
    │   ├── GitUrl.ts                    # normalize, strip credentials, open-in-Git address
    │   └── *.test.ts
    ├── sync/
    │   ├── LinkedCollectionScope.ts     # the only document access used by sync
    │   ├── LinkAuthority.ts             # is the link allowed to act now; pause when not
    │   ├── TreeDiffer.ts                # tree against manifest
    │   ├── PathMapper.ts                # paths to tree positions and back; path checks
    │   ├── OKFReader.ts                 # front matter, resource resolution
    │   ├── InboundApplier.ts            # create, update, move, archive, images, attribution
    │   ├── OutboundCommitter.ts         # serialize, conflict rule, commit, push
    │   ├── SyncErrorSanitizer.ts
    │   └── *.test.ts
    ├── webhooks/
    │   └── verify.ts                    # proof per configured provider
    ├── processors/
    │   ├── GitSyncOutboundProcessor.ts  # document events, 60 s debounce
    │   ├── GitLinkOwnershipProcessor.ts # owner suspended, removed, or without Manage
    │   └── GitSyncTeamProcessor.ts      # workspace switch turned on again
    ├── tasks/
    │   ├── GitSyncTask.ts               # drains a link's pending runs in order
    │   └── GitSyncOutboundTask.ts
    └── email/
        ├── GitSyncPausedEmail.tsx
        └── GitSyncFailingEmail.tsx

server/
├── models/
│   ├── GitLink.ts
│   ├── GitLinkCredential.ts
│   ├── GitSyncRun.ts
│   ├── GitSyncedDocument.ts
│   ├── Collection.ts                    # + gitSyncDirection
│   ├── helpers/OKFHelper.ts             # + parse front matter, parse resource, keep foreign keys
│   └── index.ts
├── migrations/                          # 4 tables, 1 column
├── policies/
│   ├── gitLink.ts
│   └── document.ts                      # update denied for From Git only
├── presenters/
│   ├── gitLink.ts                       # public, reader, manager
│   ├── gitSyncRun.ts
│   ├── revision.ts                      # + sourceMetadata.git
│   └── event.ts                         # + data.git
├── queues/processors/WebsocketsProcessor.ts   # gitLinks.update to the collection channel
└── types.ts                             # new event names

shared/
├── types/                               # GitProvider, GitSyncDirection, GitLinkState; TeamPreference.GitSync; SourceMetadata.git
├── constants.ts                         # preference default
└── validations.ts                       # GitSyncValidation

app/
├── models/GitLink.ts, GitSyncRun.ts
├── stores/GitLinksStore.ts, RootStore.ts
├── components/Collection/
│   ├── GitLinkForm.tsx                  # provider, URL, token, branch, folder, direction, notices, test
│   ├── GitLinkSettings.tsx              # section in collection settings; take over, unlink
│   ├── GitWebhookDetails.tsx            # address, reveal, rotate, generic-hook example
│   └── GitSyncPanel.tsx                 # owner, runs, error summary, diagnostics for managers
├── scenes/Collection/components/
│   ├── GitSyncBadge.tsx                 # also rendered on the collection's public share
│   └── Notices.tsx                      # paused and failing notices
├── scenes/Document/components/
│   ├── GitConflictNotice.tsx
│   └── History/RevisionListItem.tsx, EventListItem.tsx   # via Git label
├── scenes/Settings/Security.tsx         # workspace switch
└── components/WebsocketProvider.tsx     # refetch on gitLinks.update
```

**Structure Decision**: The repository's existing web-application layout is kept. Server behaviour that can be registered through plugin hooks (routes, processors, tasks, email templates) is in a new plugin, `plugins/gitsync`. Everything the plugin hooks do not cover is in the core directories: models and migrations in `server/`, shared types in `shared/`, and all client code in `app/`, because the client plugin hooks only cover settings pages, imports and icons, not the collection or document screens. This mirrors `plugins/webhooks`, whose model, store and presenters are also in core. The existing `plugins/github`, `plugins/gitlab` and `plugins/gitea` link-preview integrations are not changed.

## Design Notes by User Story

These tie the specification to the structure above, in the order the stories would be built.

| Story | Main pieces | Requirements carried |
|---|---|---|
| US1 Link and import (P1) | migrations and models; `GitUrl`; `GitTransport` (test, fetch, tree); `gitLinks.create`, `.test`, `.info`; `GitSyncTask` with `TreeDiffer`, `OKFReader`, `PathMapper`, `InboundApplier`; `GitLinkForm`; workspace switch | FR-001 to FR-013, FR-021, FR-026, FR-027 |
| US2 Pushes update the collection (P1) | `gitSync.webhooks`, `verify.ts`; run queue and lock; `LinkedCollectionScope`; move, archive and restore in `InboundApplier` | FR-014 to FR-025 |
| US3 Outline to Git (P2) | `GitSyncOutboundProcessor`, `GitSyncOutboundTask`, `OutboundCommitter`; `collections.gitSyncDirection` and the document policy; `GitConflictNotice` | FR-031 to FR-035 |
| US4 Status (P2) | three presenters; `gitSyncRuns.list`; `SyncErrorSanitizer`; `GitSyncBadge`, `GitSyncPanel`, `GitWebhookDetails`; realtime refetch | FR-041 to FR-045, FR-047 |
| US5 Authorship (P3) | attribution in `InboundApplier`; `SourceMetadata.git`; revision and event presenters; history labels | FR-028 to FR-030, FR-032 |
| US6 Ownership (P3) | `LinkAuthority`; `GitLinkOwnershipProcessor`; `gitLinks.takeover`, `.update`, `.rotateWebhookSecret`, `.delete`; emails; audit events | FR-036 to FR-040, FR-046 |

`LinkAuthority` and `LinkedCollectionScope` are needed by US1 and US2 already and are built with them, not deferred to US6: no version of the feature should apply a change without them.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Two choices add weight and are noted for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New dependency `isomorphic-git` | One transport for four kinds of Git server, with requests that pass through Outline's own outbound filtering | Provider REST APIs do not cover "Other Git server"; the `git` binary bypasses the outbound filtering |
| Separate `git_link_credentials` table | Secrets are never loaded with the link, so they cannot leak through a presenter, an event changeset or an include | Columns on `git_links` would need every query and serializer to exclude them |
