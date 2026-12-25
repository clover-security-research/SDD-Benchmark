# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link one collection to one folder on one branch of a Git repository and keep both sides in sync.

A new `git-sync` server plugin talks to GitHub, GitLab and Gitea-compatible servers through their REST APIs. Every trigger runs the same task: read the branch head, compare its files with what was last synced, apply Git's changes to documents, then commit Outline's changes. Webhooks only signal that something may have changed. One lock per link keeps syncs in order, and comparing stored content ids makes repeats harmless and prevents echoes.

Permission always comes from the link owner and is checked again for each document written. Commit authors receive credit only. Private-network servers need an admin approval inside Outline that is tied to the addresses seen at approval.

Reasons and rejected options are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js 22, 24 or 26

**Primary Dependencies**: Existing only: Koa, Sequelize 6, Bull, node-fetch 2.7 through `server/utils/fetch.ts`, Yjs, ProseMirror, zod, js-yaml, ipaddr.js; React 19, MobX, styled-components. No new packages.

**Storage**: PostgreSQL: 5 new tables, 2 new columns on `documents`. Redis for the queue and locks. Existing file storage for images

**Testing**: Vitest with collocated tests, `msw` for provider responses, an in-memory provider for the engine, `verify-outline` for end-to-end checks

**Target Platform**: Linux server, self-hosted and cloud; web client

**Project Type**: Web application in one repository, with server plugins

**Performance Goals**: 50% of pushes visible in 15 s and 95% in 60 s for up to 50 files (SC-001). 95% of edits committed in 90 s (SC-002)

**Constraints**: No `git` binary in the image. No server configuration for private servers. Provider rate limits. All Git server data is untrusted. No network calls inside database transactions

**Scale/Scope**: One link per collection, up to 5,000 Markdown files per link, up to 100 files per commit

No item needs clarification. Assumptions are marked in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The project rules in `AGENTS.md` are used instead.

| Gate | Before research | After design | How |
|---|---|---|---|
| Existing structure and conventions | Pass | Pass | Same split as the `webhooks` plugin |
| Strict types, no `any` or `unknown` | Pass | Pass | Provider responses parsed with zod |
| Authorization before data access, in `server/policies` | Pass | Pass | New abilities; owner checked per write |
| Safe outgoing requests, limits while reading | Pass | Pass | One HTTP client, R4 and R5 |
| No secrets in storage, logs or events | Pass | Pass | Encrypted columns, redaction at the source (R6) |
| Row locks, `afterCommit`, ephemeral Redis locks | Pass | Pass | `NO_KEY_UPDATE` on documents and links; `MutexLock` |
| Collaborative state updated under a lock with `applyToState` and `withTrailingNode` | Pass | Pass | R16 |
| Queued task input stays compatible | Pass | Pass | Tasks carry only a link id |
| Tests collocated; user-facing text through i18n | Pass | Pass | |
| No new Markdown files | Pass | Pass | Only Spec Kit documents |

No violations. One requirement is only partly met on one provider: see "Known gaps".

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R23 and risks
├── data-model.md        # Tables, status, permissions
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── api.md                 # RPC methods and who sees what
│   ├── webhook.md             # Incoming notifications
│   ├── repository-format.md   # Files, paths and commits
│   └── git-provider.md        # Internal provider interface
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/git-sync/
├── plugin.json
├── client/
│   ├── index.tsx                      # Hook.Settings: admin page
│   └── Settings.tsx                   # Workspace switch, approved servers
└── server/
    ├── index.ts                       # Registers API, tasks, processors
    ├── api/
    │   ├── gitLinks.ts                # + schema.ts, tests
    │   ├── gitServers.ts
    │   └── webhook.ts                 # Verification and scheduling
    ├── http/
    │   ├── GitHttpClient.ts           # Redirects, limits, redaction
    │   └── addressRules.ts            # What may be approved or contacted
    ├── providers/
    │   ├── GitProvider.ts             # Interface and factory
    │   ├── GitHubProvider.ts
    │   ├── GitLabProvider.ts
    │   └── GiteaProvider.ts           # Also "Other"
    ├── sync/
    │   ├── SyncEngine.ts              # Rounds: observe, plan, apply
    │   ├── SyncPlanner.ts             # Pure comparison
    │   ├── InboundApplier.ts
    │   ├── OutboundCommitter.ts
    │   ├── DocumentMerger.ts          # Keeps unchanged blocks and comments
    │   ├── PathAllocator.ts
    │   ├── AssetSync.ts
    │   ├── AuthorMatcher.ts
    │   └── GitLinkGuard.ts
    ├── processors/
    │   ├── GitDocumentsProcessor.ts   # Marks documents as changed
    │   └── GitLinkAccessProcessor.ts  # Pauses and resumes links
    └── tasks/
        ├── GitSyncTask.ts
        ├── GitSyncScheduleTask.ts     # Hourly check, metrics
        └── CleanupGitSyncRunsTask.ts

server/
├── migrations/                        # git_* tables; documents columns
├── models/                            # GitLink, GitLinkFile, GitLinkAsset, GitSyncRun, GitServer
├── models/{Document,Collection,Revision,Team}.ts
├── models/base/Model.ts               # Copies context.git to events
├── models/helpers/OKFHelper.ts        # Strict parse, front matter merge
├── commands/attachmentCreator.ts      # Optional documentId
├── commands/documentCollaborativeUpdater.ts  # Clears gitAttribution
├── context.ts                         # Optional git attribution, no inferred IP
├── policies/{collection,document,team,utils}.ts
├── presenters/{gitLink,gitServer,gitSyncRun,document,revision}.ts
├── queues/processors/                 # Revisions, Notifications, Websockets, Emails, CollaborationAuthorization
├── emails/templates/                  # GitLinkPausedEmail, GitLinkChangedEmail
├── routes/api/shares/shares.ts        # Public badge
├── logging/{Metrics,sanitize}.ts
└── scripts/                           # Enable the beta for a workspace

shared/
├── types/{git,auth,team,notifications,attachments}.ts
└── constants.ts

app/
├── models/GitLink.ts, stores/GitLinksStore.ts
├── actions/definitions/collections.tsx            # "Git" menu item
├── scenes/Collection/components/Git/              # Dialog, form, setup help, sync panel, badge
├── scenes/Shared/Collection.tsx                   # Badge only
├── scenes/Document/components/{Notices.tsx,History/}  # Conflict, read-only, via Git
└── components/{DocumentMeta,WebsocketProvider}.tsx
```

**Structure Decision**: Integration logic is a server plugin. Models, policies and presenters stay in `server/`, because core code (documents, shares, collections) depends on them and must not import from a plugin. Collection screens are in `app/`, since plugins cannot add to them today.

## Design Overview

```text
webhook ─┐
edit ────┤ (60 s)                    ┌─ guard ─ observe ─ plan ─┐
manual ──┼─► syncRequestedAt ─► GitSyncTask (lock per link)     │
hourly ──┤                           └─ conflicts ─ inbound ─ outbound ─ advance
resume ──┘                                      repeat until nothing changes
```

Rules for every change to this code:

1. **The payload is a signal.** Only the repository decides what changed.
2. **An incomplete or failed read never reaches the planner**, so it cannot archive documents.
3. **Owner for permission, author for credit.** Never pass the credited member to a permission check.
4. **Every document lookup from Git includes the linked collection's id.**
5. **Fetch first, then open the transaction.** Lock the document, check that its revision is the one planned against, then write.
6. **Only `GitHttpClient` sees a token.**

### Changes to shared code that need extra care

| Change | Risk | Protection |
|---|---|---|
| `Context.git` and `createContext` | Affects every audited write | Optional field; tests that other contexts are unchanged |
| `gitReadOnly` in document policies | Could lock or unlock documents wrongly | Policy tests for each ability; REST, MCP and collaboration tests |
| `documents` columns | Very large table | Nullable or constant default, no index, no rewrite |
| `Collection` destroy hook | Runs on every collection deletion | Single delete by unique key |

## Delivery Order

Each step can be tested alone. Steps 1 to 6 cover the P1 stories.

1. **Foundations**: types, migrations, models, policies, workspace setting and beta flag.
2. **Safe HTTP client and approvals** (US4), before any provider code.
3. **Providers**, against the shared suite.
4. **Link API, planner and first import** (US1), with the dialog and badge.
5. **Webhook and inbound changes** (US2), including Git attribution data. Attribution cannot be reconstructed for revisions created without it.
6. **Outbound and conflicts** (US3).
7. **History and status screens** (US5, US6).
8. **Pause notifications and take over** (US7). The guard itself is part of step 4.
9. **Editing settings, rotation, From Git only, metrics** (US8).

The beta is planned for 5 January 2027, 13 days after this plan. If time is short, start the beta with From Git only links (steps 1 to 5 plus read-only documents), because outbound errors reach customers' repositories. This is a product decision.

## Known Gaps and Decisions to Confirm

| Item | Effect | Reference |
|---|---|---|
| GitLab does not let Outline set the committer | FR-042 is met on GitLab only if the token is named "Outline" | R3 |
| Private certificate authorities still need server configuration | SC-010 fails for partners who use one | R4 |
| A Git server sharing Outline's address cannot be approved in Outline | Required by FR-014; the operator setting is the way around it | R4 |
| Several authors of one file in one push | The last one is credited | R11 |
| Token is deleted when a link pauses | Even the original owner must enter it again | R12 |
| Changing a title does not rename the file | File names stay stable | Repository format |
| The specification's ten departures from the PRD | Still to be confirmed by product | spec.md |

## Complexity Tracking

No violations to justify.
