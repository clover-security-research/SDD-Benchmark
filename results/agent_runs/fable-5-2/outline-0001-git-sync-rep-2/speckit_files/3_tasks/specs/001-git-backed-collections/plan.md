# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Link one Outline collection to one folder on one branch of a Git repository (GitHub, GitLab, Gitea or any HTTPS Git server) and keep the two in sync in both directions using OKF files (Markdown with YAML front matter).

Technical approach, from [research.md](./research.md):

- A new `gitsync` plugin holds the server API, the webhook endpoint, the background tasks, the event processors and the provider clients. The Sequelize models, migrations, policies and shared types live in core, the same split the existing `webhooks` plugin uses. The client UI lives in `app/`, because the badge, the document notices and the history labels sit inside core scenes.
- A link's visible settings (`git_syncs`) and its secrets (`git_sync_credentials`) are separate tables. Secrets use the existing `@Encrypted` column decorator and are never loaded by presenters.
- Every outbound request goes through one `GitHttpClient` built on `server/utils/fetch.ts`, so the existing private-address filtering and `ALLOWED_PRIVATE_IP_ADDRESSES` apply. Redirects are followed manually and only to the same origin, so a token is never sent to another host.
- One webhook endpoint, `POST /api/gitSync.webhooks/:webhookId`, verifies each delivery with the method that belongs to the link's stored provider, records a pending `git_sync_runs` row and schedules a task. Runs for a link are drained in order under a Redis lock.
- Inbound files are parsed with the existing `DocumentConverter` and applied through `documentCreator`, `documentUpdater`, `documentMover` and `Document.archiveWithCtx`, acting as the link owner with a new `AuthenticationType.GIT`. Every lookup of a target document is scoped to the linked collection.
- Outbound commits are triggered by document events, debounced at 60 seconds per document, and written with a compare-and-swap on the file's last synced blob so that a changed file produces a conflict copy instead of an overwrite.
- *From Git only* is enforced in policies through a denormalised `collections.gitSyncDirection` column, so every write path (API, collaboration server, MCP) is covered.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22/24/26, as pinned in `package.json`

**Primary Dependencies**: Koa 3 with `@koa/router`, Sequelize 6 with `sequelize-typescript`, Bull 4 (Redis queues), Zod (request schemas), `js-yaml` (front matter), Y.js and Hocuspocus (collaboration), React 19, MobX 6, styled-components. One new dependency: `isomorphic-git`, used only for the *Other Git server* provider over smart HTTP (see research R3)

**Storage**: PostgreSQL (four new tables, one new column on `collections`), Redis (per-link lock, debounce keys, rate limiting, through `Redis.ephemeralClient`), existing file storage for image attachments

**Testing**: Vitest. Collocated `*.test.ts` files, run one file at a time with `yarn test path/to/file.test.ts`. Server tests that use `vi.mock` start with `// @vitest-isolate true`

**Target Platform**: Linux server (self-hosted and cloud), responsive web client

**Project Type**: Web application in a monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: SC-001 (push visible in Outline within 15 s median, 60 s p95), SC-002 (Outline edit committed within 2 min p95). The webhook endpoint only verifies, inserts one row and schedules one task, so it answers within the providers' delivery timeouts

**Constraints**: All outbound requests subject to the existing request filtering. Limits enforced while reading, not after buffering. No token, secret or URL credential in any response, event, log line or error detail. No document outside the linked collection is read, changed, moved, archived or committed

**Scale/Scope**: Limits fixed in research R10: 500 Markdown files per run, 1 MB per Markdown file, image size capped by the existing `DocumentAttachment` upload preset, 100 MB read per run, 5 MB webhook body, 60 webhook deliveries per minute per link, 500 character error excerpts. Roughly 4 server models, 9 authenticated API routes, 1 webhook route, 6 tasks, 3 processors, 4 provider clients and about 10 client components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It has no ratified principles, so it defines no gates. Nobody was available to ratify one, and `/speckit-constitution` is a separate step, so the file was left unchanged. The gates below are taken from the repository's checked-in rules in `AGENTS.md`, which are the binding conventions for this codebase.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Authorisation checked before data access, with cancan policies | PASS | PASS | Every route calls `authorize` against a `GitSync` policy that defers to `can(user, "update", collection)`. Background runs re-check the owner before every run |
| Routes stay thin, validated by schemas, formatted by presenters | PASS | PASS | Zod schemas in `plugins/gitsync/server/api/schema.ts`, presenters take an explicit `isManager` flag, logic in commands and tasks |
| Slug-accepting parameters resolve to the canonical `id` | PASS | PASS | Routes load the collection, then use `collection.id` for every query and write |
| Transactions for multi-table writes, row locks with `NO_KEY_UPDATE` | PASS | PASS | Link create, update, take-over and unlink run in one transaction each and lock the `git_syncs` row |
| Optional background work scheduled from `afterCommit`, non-fatal | PASS | PASS | Runs and tasks are scheduled after commit. A queue failure leaves a pending run that the sweeper picks up |
| Locks, rate limits and request-path caches use `Redis.ephemeralClient` | PASS | PASS | Per-link run lock, debounce keys and the webhook limiter all use it |
| Untrusted bodies limited while being read | PASS | PASS | `GitHttpClient` counts bytes while streaming and aborts at the per-file and per-run limits |
| Server-side content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` | PASS | PASS | Inbound updates go through `documentUpdater`, which already does both under a row lock |
| Rate limiter on sensitive endpoints | PASS | PASS | Webhook, test, reveal and rotate routes are rate limited |
| Secrets not stored in plain text, not exposed in errors or logs | PASS | PASS | `@Encrypted` columns in a separate table, one redaction helper used for errors, events and logs |
| Subscription-controlled emails check in `beforeSend` | PASS | PASS | The paused-link email reloads the recipient and checks they still manage the collection |
| No new Markdown files, no new test directories, named exports, JSDoc on exports | PASS | PASS | Only Spec Kit documents under `specs/` are Markdown. Tests are collocated |
| Dependencies added with yarn | PASS | PASS | `isomorphic-git` added with `yarn add` |

No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # Authenticated RPC endpoints and presenters
│   ├── webhook.md       # Inbound push endpoint and verification per provider
│   └── files.md         # OKF file format, path mapping, commit format
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── gitSync.ts                    # GitSyncProvider, GitSyncDirection, GitSyncState, run enums
│   ├── auth.ts                       # + AuthenticationType.GIT
│   ├── attachments.ts                # SourceMetadata reused (createdByName, externalId, externalUrl)
│   └── index.ts                      # + TeamPreference.GitSync
├── constants.ts                      # + TeamPreferenceDefaults[GitSync] = true
└── validations.ts                    # + GitSyncValidation (lengths, limits)

server/
├── models/
│   ├── GitSync.ts                    # link settings and state
│   ├── GitSyncCredential.ts          # encrypted access token and webhook secret
│   ├── GitSyncRun.ts                 # one inbound or outbound attempt
│   ├── GitSyncFile.ts                # path <-> document pairing
│   ├── Collection.ts                 # + gitSyncDirection column
│   ├── Revision.ts                   # createFromDocument accepts source metadata
│   └── index.ts
├── migrations/
│   └── <timestamp>-create-git-sync.js
├── policies/
│   ├── gitSync.ts                    # read, update, delete, readSecret
│   ├── collection.ts                 # content abilities denied when From Git only
│   ├── document.ts                   # content abilities denied when From Git only
│   └── utils.ts                      # + isCollectionContentEditable
├── routes/api/
│   ├── index.ts                      # raw-body matcher also covers ".webhooks/:id"
│   └── shares/shares.ts              # + optional gitSync summary on public shares
├── presenters/collection.ts          # + gitSyncDirection
└── types.ts                          # + GitSyncEvent, GitSyncRunEvent

plugins/gitsync/
├── plugin.json
└── server/
    ├── index.ts                      # registers API, tasks, processors, email
    ├── env.ts                        # GIT_SYNC_ENABLED and limit overrides
    ├── api/
    │   ├── gitSync.ts                # info, create, update, test, takeOver, delete,
    │   │                             # rotateSecret, revealSecret, sync, runs, webhooks
    │   ├── gitSync.test.ts
    │   └── schema.ts
    ├── presenters/
    │   ├── gitSync.ts
    │   └── gitSyncRun.ts
    ├── commands/
    │   ├── gitSyncCreator.ts
    │   ├── gitSyncUpdater.ts
    │   ├── gitSyncDestroyer.ts
    │   └── gitSyncPauser.ts          # pause, resume, take over
    ├── providers/
    │   ├── GitProvider.ts            # interface: test, head, compare, readFile, commit
    │   ├── GitHttpClient.ts          # filtered fetch, same-origin redirects, byte limits
    │   ├── GitHubProvider.ts
    │   ├── GitLabProvider.ts
    │   ├── GiteaProvider.ts
    │   ├── GenericGitProvider.ts     # smart HTTP through isomorphic-git
    │   └── index.ts                  # provider for a link
    ├── webhooks/
    │   ├── verify.ts                 # one verifier per provider
    │   └── parse.ts                  # ref, before, after and paths per provider
    ├── helpers/
    │   ├── RepositoryUrlHelper.ts    # HTTPS check, credential stripping, web links
    │   ├── GitSyncPathHelper.ts      # normalise, confine, path <-> tree mapping
    │   ├── GitSyncFileHelper.ts      # OKF parse and serialise, identity reference
    │   └── RedactionHelper.ts        # redact token, secret, URL credentials; excerpts
    ├── tasks/
    │   ├── GitSyncInboundTask.ts     # drains pending runs for one link
    │   ├── GitSyncOutboundTask.ts    # commits one document change
    │   ├── GitSyncSweepTask.ts       # cron: picks up stranded pending runs
    │   ├── GitSyncOwnerCheckTask.ts  # pauses links whose owner lost authority
    │   ├── GitSyncPausedNotificationsTask.ts
    │   └── CleanupGitSyncRunsTask.ts # cron: removes old runs
    ├── processors/
    │   ├── GitSyncDocumentProcessor.ts   # document events -> debounced outbound task
    │   ├── GitSyncOwnershipProcessor.ts  # user, membership, team events -> owner check
    │   └── GitSyncCollectionProcessor.ts # collection archive and delete -> unlink
    └── email/templates/GitSyncPausedEmail.tsx

app/
├── models/GitSync.ts, GitSyncRun.ts
├── stores/GitSyncsStore.ts, GitSyncRunsStore.ts, RootStore.ts
├── components/GitSync/
│   ├── GitSyncBadge.tsx
│   ├── GitSyncPanel.tsx
│   ├── GitSyncForm.tsx
│   ├── GitSyncWebhookDetails.tsx
│   ├── GitSyncRunListItem.tsx
│   └── GitSyncTakeOver.tsx
├── actions/definitions/collections.tsx       # "Git sync…" action for managers
├── scenes/Collection/components/CollectionMeta.tsx  # badge
├── scenes/Shared/Collection.tsx                     # opt-in badge on public shares
├── scenes/Document/components/Notices.tsx           # read-only and conflict notices
├── scenes/Document/components/History/utils.ts      # "via Git" label with author
└── scenes/Settings/Security.tsx                     # workspace switch
```

**Structure Decision**: Server behaviour is a plugin (`plugins/gitsync/server`), matching how `plugins/webhooks`, `plugins/github`, `plugins/gitlab` and `plugins/gitea` are organised, and leaving those three link-preview plugins untouched. Models, migrations, policies and shared types are in core because policies and the collaboration server must read them without depending on a plugin. The client is in `app/` because the client plugin hooks (`Settings`, `Imports`, `Icon`, `MentionProvider`, `InstanceUrl`) offer no extension point for the collection header, document notices or history list.

## Phase Outline

Phases follow the spec's priorities so that each user story can be delivered and tested on its own. Task breakdown belongs to `/speckit-tasks`.

1. **Foundation**: shared types, migration, models, policies, `GitHttpClient`, redaction and URL helpers, provider interface.
2. **US1 Link and import**: management API, test connection, creation with initial import run, link form and webhook details.
3. **US2 Inbound**: webhook endpoint, verification, run queue, file application, images, live updates.
4. **US3 Outbound**: document processor, debounce, commits, moves, conflict copies, *From Git only* read-only.
5. **US4 Status**: badge, sync panel, public-share opt-in, manager-only detail.
6. **US5 Attribution**: revision metadata and history labels, commit author and committer.
7. **US6 Ownership**: pause on owner change, notifications, take over, unlink, audit events.

## Decisions needing human confirmation

Nobody was available during planning. These were decided here and should be reviewed before `/speckit-implement`:

- The spec's ten "Deliberate deviations from the PRD" are carried into the design unchanged. They still need Product and Engineering confirmation.
- The repository has no feature-flag system, so the spec's `gitSync` flag is implemented as the `GIT_SYNC_ENABLED` environment variable (installation level) plus the `TeamPreference.GitSync` workspace switch (research R1).
- A commit named in a push is only read after confirming it is reachable from the linked branch (research R6). This is stricter than FR-015 states and costs one extra request per run.
- Retitling a document in Outline changes the `title` in its file but does not rename the file. Only re-parenting moves the file (research R8).
- `isomorphic-git` is a new production dependency (research R3).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
