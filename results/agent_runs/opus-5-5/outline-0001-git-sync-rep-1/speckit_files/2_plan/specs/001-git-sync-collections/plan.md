# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-sync-collections` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Link one Outline collection to one folder on one branch of a GitHub, GitLab, Gitea or Gitea-compatible repository, and keep both sides in sync using the OKF bundle format Outline already exports. A new server plugin (`plugins/git-sync`) provides a `gitLinks.*` RPC API, one authenticated webhook endpoint for all providers, and Bull tasks for inbound and outbound sync. Three new models (`GitLink`, `GitSyncRun`, `GitSyncFile`) live in `server/models`.

Inbound sync treats a webhook only as a notification. It reads the branch head and the folder tree from the provider with the link's encrypted token, diffs them against the stored per-file blob SHAs, and applies creates, updates, moves and archives inside the linked collection only. It runs under a collection-scoped actor and records revisions immediately, with a *via Git* authorship label. The label credits a member only when the provider verifies the commit signature.

Outbound sync debounces document events to one commit per document per 60 seconds. It writes a single commit with the editor as author and Outline as committer, and creates a `.outline-conflict.md` copy when the file changed in Git. All provider traffic goes through the existing SSRF-filtering `fetch` with redirects disabled, bounded body reads and a redactor. Links pause when their owner is suspended or removed, and any collection manager can take over.

## Technical Context

**Language/Version**: TypeScript (strict, `typescript` ^7) on Node.js 22/24/26 (per `package.json` `engines`). React 19 for the client

**Primary Dependencies**: Koa 3 RPC API and `server/middlewares` (`auth`, `validate`, `transaction`, `rateLimiter`, `feature`, `validateWebhook`). Sequelize 6 with `sequelize-typescript`. Bull 4 tasks and processors (`BaseTask`, `BaseProcessor`). `node-fetch` through `server/utils/fetch.ts` with `requestFilteringAgent`. `js-yaml`. Existing `DocumentConverter`, `DocumentHelper`, `OKFHelper`, `documentMover`, `attachmentCreator` and `APIUpdateExtension` (Hocuspocus/Y.js). MobX 6 stores and styled-components on the client. No new runtime dependencies

**Storage**: PostgreSQL: new tables `git_links`, `git_sync_runs` and `git_sync_files`. Nullable `revisions.userId` and `documents.lastModifiedById`. New `collections.sourceControlled`. Redis: Bull queues, per-link `MutexLock` and dirty flags on `Redis.ephemeralClient`, rate limiters. Credentials are stored with the existing `@Encrypted` decorator (AES-256-CBC with `SECRET_KEY`)

**Testing**: Vitest with collocated `*.test.ts` files. Test database and `server/test/factories.ts`. MSW (`server/test/msw.ts`) with an in-memory fake Git provider. `// @vitest-isolate true` for files that use `vi.mock`. `yarn tsc`, `yarn lint` (Oxlint) and `yarn format` (oxfmt)

**Target Platform**: Linux server (cloud and self-hosted Docker) and modern desktop and mobile browsers

**Project Type**: Web application (monorepo: `app/` client, `server/` API and workers, `shared/` types, `plugins/` extensions)

**Performance Goals**: Push-to-visible median < 15 s (SC-002). First import of 200 documents < 5 min (SC-001). 95% convergence within 60 s after the debounce window. One tree request plus one blob request per changed file per push. Batches of 1,000 files without blocking other links

**Constraints**: No credential in any stored URL, log, event, error or non-manager response (SC-004). Every request goes through the filtering agent with no per-link bypass (FR-009, FR-010). Markdown ≤ 1 MB. Error excerpts ≤ 2 KB. Body limits enforced while streaming. One run at a time per link. Writes only inside the linked collection (SC-005). Pause takes effect within 1 minute of owner suspension (SC-006)

**Scale/Scope**: Thousands of linked collections on cloud, repositories with up to about 10k files in the linked folder, pushes of more than 1,000 files. 3 new models, about 10 API methods, 1 webhook endpoint, 2 sync tasks, 3 processors, 1 cleanup task. Client: collection Git settings dialog, badge, sync panel, two document notices and a workspace toggle

All Technical Context items were resolved in [research.md](./research.md). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The repository's binding engineering rules are in `AGENTS.md`, and those are used as the constitution for this gate. Decision recorded: the gate is evaluated against AGENTS.md.

| # | Gate (from AGENTS.md) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| 1 | Use the repository's languages, structure and conventions. Plugins for optional features. Models in `server/models/`. Stores in `app/stores/` | PASS | PASS | R1. Plugin `plugins/git-sync`, models in `server/models`, `GitLinksStore` in `app/stores` |
| 2 | TypeScript strict, no `any`, avoid `unknown` and type assertions, interfaces for object shapes, JSDoc on all exported members | PASS | PASS | Provider payloads parsed with zod schemas instead of casts. Nullable columns modelled as `string \| null` so `tsc` finds every reader (R10) |
| 3 | API: thin routes, validation schemas, presenters, model methods or commands for logic, slug → canonical `id` | PASS | PASS | [contracts/api.md](./contracts/api.md). `GitLink` model methods. `gitSyncApplier` command. Three presenter levels (R14) |
| 4 | Authorization: policies in `server/policies`, verify permissions before data access, account credential routes limited to app auth | PASS | PASS | `readGitLink`/`manageGitLink` abilities. Uniform not-found (FR-041). MCP excluded from credential endpoints |
| 5 | Database: migrations through the Sequelize CLI, transactions for multi-table writes, indexes, `Op.and` for combined filters, replace JSON values instead of mutating them, `afterCommit` + `scheduleOptional` for background work, row locks for content replacement | PASS | PASS | data-model.md indexes. Inbound batches in transactions with `LOCK.UPDATE` on documents (R8). Runs queued in `afterCommit` |
| 6 | Real-time: server content replacement uses `withTrailingNode` + `DocumentHelper.applyToState` under a row lock. Bulk deletes go per item with context | PASS | PASS | R8 uses `applyMarkdownToDocument`. Archives go one by one through `archiveWithCtx` |
| 7 | Security: SSRF protection, URL sanitization, limits enforced while consuming untrusted bodies, secrets in env or encrypted, rate limiting on sensitive endpoints, log sanitization, no sensitive data in errors | PASS | PASS | R5 (filtering `fetch`, `redirect: manual`, streaming limits, redactor, generic blocked-address message). R6 (signatures, constant time, uniform 404, rate limits). `@Encrypted` columns |
| 8 | Email: subscription-controlled emails check the subscription in the template's `beforeSend` | PASS | PASS | R12 `GitSyncAttention` email |
| 9 | Performance: `Redis.ephemeralClient` for locks. Pagination. No blocking of other work | PASS | PASS | R7 per-link `MutexLock`, batches, paginated `gitLinks.runs` |
| 10 | Testing: Vitest, collocated tests, no new test directories, mocks in `__mocks__`, isolation flag with `vi.mock` | PASS | PASS | R18, quickstart.md |
| 11 | UI: functional components, `observer` where needed, styled-components, a11y, no `useLocation` in persistent components, US English strings, no manual translation strings | PASS | PASS | Badge and panel are collection-scene components. Strings go through `t()` and are extracted automatically |
| 12 | Do not create new Markdown files (outside Spec Kit documents) | PASS | PASS | No `.md` files are planned in source. Spec Kit documents are exempt per the user instruction |

**Result**: All gates pass and there are no unjustified violations. Two design choices need explicit justification. They are not violations, but they widen existing contracts and are listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync-collections/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # gitLinks.* RPC methods and changed existing payloads
│   ├── webhook.md       # inbound webhook authentication and responses
│   └── okf-git-layout.md# file layout, front matter and commit metadata
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/git-sync/
├── plugin.json                         # { id: "git-sync", name: "Git sync" }
├── server/
│   ├── index.ts                        # registers API, processors and tasks when GIT_SYNC_ENABLED
│   ├── env.ts                          # GIT_SYNC_ENABLED (feature flag "gitSync", R2)
│   ├── api/
│   │   ├── gitLinks.ts                 # create/info/runs/test/update/rotateSecret/sync/takeOver/delete/dismissConflict
│   │   ├── webhook.ts                  # gitLinks.webhook (R6)
│   │   ├── schema.ts                   # zod request schemas
│   │   ├── gitLinks.test.ts
│   │   └── webhook.test.ts
│   ├── providers/
│   │   ├── BaseGitProvider.ts          # getHead, listTree, getBlob, getCommitAuthorship, commitChanges, getRepository
│   │   ├── GitHubProvider.ts
│   │   ├── GitLabProvider.ts
│   │   ├── GiteaProvider.ts            # also used for "other"
│   │   └── *.test.ts
│   ├── utils/
│   │   ├── GitHttpClient.ts            # wraps server/utils/fetch: no redirects, streaming limits, error mapping (R5)
│   │   ├── GitRedactor.ts              # credential redaction (FR-040)
│   │   ├── GitSyncScope.ts             # collection-scope write guard (R9)
│   │   ├── OKFTreeMapper.ts            # path ↔ tree mapping, resource parsing (contracts/okf-git-layout.md)
│   │   ├── GitAuthorshipResolver.ts    # signature-verified attribution (R10)
│   │   └── *.test.ts
│   ├── commands/
│   │   ├── gitSyncApplier.ts           # applies a diff batch to the collection (R8)
│   │   └── gitSyncCommitter.ts         # builds and writes an outbound commit (R4, R11)
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts       # per-link lock, head + tree diff, batches
│   │   ├── GitSyncOutboundTask.ts      # 60 s debounced per document
│   │   ├── GitSyncMetricsTask.ts       # daily cron: linked collections gauge
│   │   ├── CleanupGitSyncRunsTask.ts   # daily cron: retention (R17)
│   │   └── *.test.ts
│   ├── processors/
│   │   ├── GitSyncOutboundProcessor.ts # document events → outbound task (R11)
│   │   ├── GitSyncOwnerProcessor.ts    # users.suspend/delete/demote → pause (R12)
│   │   ├── GitSyncCollectionProcessor.ts # collection archive/restore/delete, teams.update toggle
│   │   └── *.test.ts
│   ├── presenters/gitLink.ts           # badge / runs / manager shapes (R14)
│   └── __mocks__/FakeGitProvider.ts
└── shared/GitSyncUtils.ts              # provider enum, URL/folder/branch validation shared with client

server/
├── models/GitLink.ts, GitSyncRun.ts, GitSyncFile.ts (+ tests), index.ts (exports)
├── models/Revision.ts, Document.ts, Collection.ts   # nullable author columns, sourceControlled
├── migrations/<ts>-create-git-sync-tables.js, <ts>-nullable-revision-document-authors.js, <ts>-add-collection-source-controlled.js
├── policies/collection.ts, document.ts              # readGitLink, manageGitLink, read-only rules (R15)
├── presenters/document.ts, revision.ts, collection.ts, share.ts   # null users, git label, badge on shares
├── routes/api/shares/shares.ts                      # badge on collection shares (FR-038)
├── queues/tasks/*Notifications*Task.ts              # skip unverified Git actor (R10)
├── emails/templates/GitSyncAttentionEmail.tsx       # beforeSend subscription check
├── types.ts                                         # GitSyncEvent
└── test/factories.ts                                # buildGitLink, buildGitSyncRun, buildGitSyncFile

shared/
├── types/team.ts, auth.ts, attachments.ts, notifications.ts   # TeamPreference.GitSync, AuthenticationType.GitSync, SourceMetadata.git, NotificationEventType
└── constants.ts                                               # TeamPreferenceDefaults[GitSync]

app/
├── models/GitLink.ts, GitSyncRun.ts; models/Revision.ts, Document.ts (nullable users)
├── stores/GitLinksStore.ts (+ RootStore registration)
├── components/Collection/GitSync/GitSyncSettings.tsx, GitSyncBadge.tsx, GitSyncPanel.tsx
├── scenes/Collection/components/Header.tsx, Notices.tsx       # badge and paused/error notice
├── scenes/Document/components/Notices.tsx                     # "edited in Git", conflict notice
├── scenes/Document/components/History* / Insights.tsx         # "Name via Git" rendering
├── scenes/Shared/…                                            # badge on public collection shares
├── actions/definitions/collections.tsx                        # "Git sync…" action for managers
└── scenes/Settings/Security.tsx                               # workspace Git sync toggle
```

**Structure Decision**: Outline's existing monorepo layout (web application: `app/` + `server/` + `shared/` + `plugins/`). Provider- and sync-specific server code goes in a new `plugins/git-sync` plugin, following `plugins/webhooks`. Persistent models, policies, presenters and cross-cutting type changes stay in core `server/` and `shared/`, because core code (document policies, revisions, shares) depends on them. The client UI is in core `app/`, because client plugin hooks only cover settings pages, imports, icons and mentions.

## Phase summaries

- **Phase 0, Research** ([research.md](./research.md)): R1–R18 resolve placement, flags, provider read and write strategy, network safety, webhook schemes, ordering, the apply pipeline, scoped permissions, authorship, outbound debounce and loop prevention, offboarding, file layout, visibility, read-only mode, metrics, retention and testing.
- **Phase 1, Design**: [data-model.md](./data-model.md) (3 new tables, 5 changed models and types, state machines). Contracts in [contracts/api.md](./contracts/api.md), [contracts/webhook.md](./contracts/webhook.md) and [contracts/okf-git-layout.md](./contracts/okf-git-layout.md). Validation guide in [quickstart.md](./quickstart.md).

## Decisions made without stakeholder input

These are recorded here and in research.md because nobody was available to answer questions:

1. The workspace toggle is in Settings → Security, because there is no "Settings → Features" page (R2).
2. The `gitSync` flag is a plugin environment variable plus a team-preference default, flipped at GA (R2).
3. A member is credited only for **signature-verified** commits. Unsigned commits show "Name via Git" (R10). This is stricter than "verified email" alone. Risk to SC-007 is recorded.
4. `revisions.userId` and `documents.lastModifiedById` become nullable instead of introducing a service user (R10).
5. New documents created from Git use the link owner as `createdById`, following the import precedent (R10).
6. GitLab commits use the token's account as committer, because GitLab's API cannot set a custom committer (R4).
7. Archiving a document in Outline deletes its file in Git, and restoring it re-creates the file (R11).
8. A sibling `a.md` next to folder `a/` is accepted as the folder's parent document for compatibility with existing OKF exports (R8).
9. Webhook rejections all return `404 {"ok":false}` (R6).
10. Run retention is 100 runs or 30 days per link, whichever keeps more (R17).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following widen existing contracts and are justified here for reviewers:

| Change | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `revisions.userId` and `documents.lastModifiedById` become nullable | FR-024 forbids attributing unverified Git changes to any member | A hidden service user would have to be excluded from every user query (lists, mentions, seats, groups, exports). Missing one is a security and billing bug. Attributing to the owner misattributes. Nullable types let `tsc` list every affected reader |
| New `collections.sourceControlled` column that duplicates link state | Document policies are synchronous and use preloaded collections (FR-030) | Adding a `GitLink` include to every collection scope costs a join on every collection query |
| Per-link Redis lock plus dirty flag instead of a queue per link | FR-017 needs serial per-link runs without blocking other links | Bull has no per-key serial queues. A queue per link does not scale to thousands of links |
