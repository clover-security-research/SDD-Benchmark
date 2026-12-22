# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Link one Outline collection to one folder on one branch of a GitHub, GitLab, Gitea or Gitea-compatible repository and keep them in sync using OKF files (YAML front matter + Markdown). Inbound, a per-link webhook verified by the link's configured provider queues a task that confirms the pushed commit is on the branch through the provider's REST API, diffs from the last synced commit, and applies files to documents as the link owner through the existing document commands (so open editors update through collaborative state). Outbound, a 60-second debounced task commits each changed document's OKF file, writing a `.outline-conflict.md` copy instead of overwriting when Git changed the file since the last sync. All provider and image traffic goes through Outline's filtered `fetch` with streaming limits; credentials are encrypted, stripped from URLs and never presented. Syncing pauses when the owner becomes ineligible until a manager takes over. The work is packaged as a new `plugins/git-sync` plugin plus three core models, with UI in the collection scene. Technical decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js 22/24/26 per `package.json` `engines`

**Primary Dependencies**: Koa 3 + `koa-body` (API), Sequelize 6 / sequelize-typescript (ORM), Bull 4 (queues via `BaseTask`/`BaseProcessor`), Y.js + y-prosemirror (collaborative state via `DocumentHelper.applyToState`), `js-yaml` (front matter), React 19 + MobX 6 + styled-components (client), existing `server/utils/fetch.ts` with the vendored request-filtering agent, `MutexLock` and `RateLimiter` on `Redis.ephemeralClient`. **No new npm dependencies.**

**Storage**: PostgreSQL (new tables `git_links`, `git_sync_runs`, `git_synced_files`; new key in `revisions.sourceMetadata`; new team preference), Redis (locks, rate limits, Bull), existing `FileStorage` for imported images

**Testing**: Vitest (`yarn test <file>`), collocated `*.test.ts`, `server/test/factories.ts` builders, `getTestServer()` for routes, `msw` (`server/test/msw.ts`) for provider HTTP

**Target Platform**: Linux server (self-hosted and cloud) and the responsive web client

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Push → visible in Outline median < 15 s, p95 < 60 s for ≤ 20 changed files (SC-001); Outline edit → on branch < 2 min p95 (SC-002, 60 s debounce + one commit); first import of 200 documents < 10 min (SC-004); webhook handler responds in < 200 ms (verify and enqueue only)

**Constraints**: Webhook body ≤ 2 MiB; ≤ 1,000 files, ≤ 1 MiB per Markdown file and ≤ 100 MiB read per run, enforced while streaming; 15 s per provider request; per-link serialization of all sync work; no token sent to a different origin or followed through redirects; private addresses blocked unless in `ALLOWED_PRIVATE_IP_ADDRESSES` (research R4, R12)

**Scale/Scope**: One link per collection; folders up to ~1,000 documents; 4 provider variants; ~11 RPC endpoints + 1 webhook; ~6 client components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The governing rules for this repository are in `AGENTS.md`, so the gates below are taken from it.

| # | Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Use existing languages, structure and conventions; no new test directories; no new Markdown outside Spec Kit docs | Pass | Pass | Plugin layout mirrors `plugins/webhooks`; models in `server/models`; tests collocated |
| G2 | Strict TypeScript, no `any`, avoid `as`/`!`, interfaces for object shapes, JSDoc on all exports, class member order | Pass | Pass | Provider interface and zod-inferred input types; enforced at review |
| G3 | Migrations via Sequelize CLI, transactions for multi-table ops, indexes | Pass | Pass | One migration; unique `(collectionId)`, `(linkId, path)`, `(linkId, documentId)`, `(linkId, createdAt)` |
| G4 | `afterCommit` + non-fatal scheduling for optional background work | Pass | Pass | Initial and take-over runs scheduled with `scheduleOptional` in `afterCommit` |
| G5 | Replace (not mutate) JSON/array attributes | Pass | Pass | `fileErrors`, `lastError` assigned as new values |
| G6 | Row locks: `LOCK.NO_KEY_UPDATE`, `lock.of` with joins | Pass | Pass | Inbound document writes go through `documentUpdater`, which already locks this way; link row updates use the same pattern |
| G7 | Slug-accepting params → use loaded model `id` | Pass | Pass | `collectionId`/`documentId` resolved once (contracts/api.md) |
| G8 | Policies in `server/policies`, verify permission before data access | Pass | Pass | New `gitLink.ts` policy + `manageGitSync` collection ability |
| G9 | Credential-changing routes `AuthenticationType.APP` only; rate-limit sensitive endpoints | Pass | Pass | Mutations APP-only; `TenPerMinute` on test/create/update; per-link webhook limit |
| G10 | Never store secrets in plain text; never expose in errors/logs; sanitize error extras | Pass | Pass | `@Encrypted` BLOBs, fixed error codes, URL credential stripping, presenter tests |
| G11 | Enforce limits while consuming untrusted bodies; filtered outbound requests | Pass | Pass | Streaming caps, filtered `fetch`, `redirect: "manual"` for authenticated calls |
| G12 | `isExternalUrl` is not proof a URL is downloadable; require absolute URL with hostname | Pass | Pass | Image rules in contracts/git-files.md |
| G13 | Server content replacement: `withTrailingNode` + `DocumentHelper.applyToState` under row lock | Pass | Pass | Reuses `documentUpdater` replace path |
| G14 | Bulk deletions/archives per item with request context | Pass | Pass | Removed files archived one by one with `archiveWithCtx` |
| G15 | Attachment URLs persisted as stable redirects (`signedUrlToAttachmentUrl`) | Pass | Pass | Own-instance image URLs normalized, not re-downloaded |
| G16 | `Redis.ephemeralClient` for locks and rate limits | Pass | Pass | `MutexLock`, `RateLimiter` |
| G17 | React: functional components, `handle*` handlers, a11y, no `useLocation` in persistent components, stable props, MobX stores with business logic | Pass | Pass | `GitLinksStore`; badge reads a narrow computed value |
| G18 | UI strings in US English, full sentences, translations extracted automatically | Pass | Pass | No manual locale edits |
| G19 | Tests with Vitest; `// @vitest-isolate true` when using `vi.mock` | Pass | Pass | `msw` avoids module mocks for providers |

**Result**: No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R14
├── data-model.md        # Tables, preference, revision metadata, events
├── quickstart.md        # Validation guide
├── contracts/
│   ├── api.md           # gitSync.* RPC endpoints and collection presenter change
│   ├── webhook.md       # gitSync.webhook verification and processing
│   └── git-files.md     # OKF file format, paths, images, commits, conflicts
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
plugins/git-sync/
├── plugin.json
├── server/
│   ├── index.ts                          # Registers API, tasks, processors when GIT_SYNC_ENABLED
│   ├── env.ts                            # GIT_SYNC_* settings (research R12)
│   ├── api/
│   │   ├── schema.ts                     # zod schemas
│   │   ├── gitSync.ts                    # test/create/info/update/rotateSecret/takeOver/delete/runs/documentInfo/dismissConflict
│   │   ├── gitSync.test.ts
│   │   ├── webhook.ts                    # gitSync.webhook
│   │   └── webhook.test.ts
│   ├── providers/
│   │   ├── BaseGitProvider.ts            # interface + shared streaming/limit/error handling
│   │   ├── GitHubProvider.ts (+ .test.ts)
│   │   ├── GitLabProvider.ts (+ .test.ts)
│   │   ├── GiteaProvider.ts  (+ .test.ts) # also used for "other"
│   │   └── index.ts                      # provider factory
│   ├── utils/
│   │   ├── RepositoryUrl.ts (+ .test.ts) # parse, strip credentials, origin, web URLs
│   │   ├── WebhookVerifier.ts (+ .test.ts)
│   │   ├── OKFParser.ts (+ .test.ts)     # front matter, UTF-8, tree building
│   │   ├── GitPaths.ts (+ .test.ts)      # folder scoping, image resolution, outbound paths
│   │   ├── GitSyncError.ts               # fixed error codes, redaction
│   │   └── GitSyncOwnerHelper.ts (+ .test.ts)
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts (+ .test.ts)
│   │   ├── GitSyncOutboundTask.ts (+ .test.ts)
│   │   └── CleanupGitSyncRunsTask.ts
│   ├── processors/
│   │   ├── GitSyncDocumentProcessor.ts (+ .test.ts)   # schedules debounced outbound
│   │   ├── GitSyncOwnerProcessor.ts (+ .test.ts)      # pause on suspension/permission loss
│   │   └── GitSyncCollectionProcessor.ts              # delete link with collection
│   └── presenters/
│       ├── gitLink.ts
│       └── gitSyncRun.ts
└── client/
    ├── index.tsx                         # Hook.Settings page registration
    ├── Icon.tsx
    └── Settings.tsx                      # Workspace toggle + linked collections list

server/
├── models/GitLink.ts (+ .test.ts), GitSyncRun.ts, GitSyncedFile.ts, index.ts
├── migrations/<timestamp>-add-git-sync.js
├── policies/gitLink.ts, collection.ts (manageGitSync), index.ts
├── presenters/collection.ts (gitSync badge)
├── models/helpers/OKFHelper.ts          # generatedBy option (no editor email by default)
├── routes/api/index.ts                  # raw-body matcher /\.webhooks?$/
├── types.ts                             # gitLinks.* event types
└── test/factories.ts                    # buildGitLink

shared/
├── types/team.ts, constants.ts          # TeamPreference.GitSync, default true
├── types/attachments.ts                 # SourceMetadata.git
└── types/gitSync.ts                     # GitProvider, GitSyncDirection, GitSyncBadge

app/
├── models/GitLink.ts, GitSyncRun.ts
├── models/Collection.ts                 # gitSync badge field
├── stores/GitLinksStore.ts, RootStore.ts
├── actions/definitions/collections.tsx  # "Git sync…" action (manageGitSync)
├── components/Collection/GitSync/
│   ├── GitSyncDialog.tsx                # form / panel switch
│   ├── GitLinkForm.tsx                  # provider, URL, token, branch, folder, direction, emails, Test connection
│   ├── GitWebhookDetails.tsx            # URL + one-time secret with copy
│   └── GitSyncPanel.tsx                 # owner, runs, last error, take over, rotate, unlink
├── scenes/Collection/components/GitSyncBadge.tsx   # also rendered on public shares
├── scenes/Document/components/GitSyncNotice.tsx    # from-Git-only and conflict notices
└── components/DocumentMeta.tsx          # "via Git" label from sourceMetadata.git
```

**Structure Decision**: Monorepo web application. Server feature code lives in a new `plugins/git-sync` plugin, gated by `GIT_SYNC_ENABLED`; persistent models, policy, presenter fields and shared types live in core because other core code (collection presenter, revisions, factories) depends on them; collection and document UI lives in `app/` because client plugin hooks cannot extend those scenes (research R1).

## Implementation Phases (for /speckit-tasks)

1. **Foundation**: migration, models, `TeamPreference.GitSync`, `SourceMetadata.git`, policy, factories, plugin skeleton and env, raw-body matcher.
2. **Providers and utilities**: `RepositoryUrl`, `GitSyncError`, `BaseGitProvider` streaming limits, three providers with msw tests, `WebhookVerifier`, `OKFParser`, `GitPaths`.
3. **US1 link and import (P1)**: `gitSync.test`/`create`/`info`, presenters, inbound task full-reconcile path, collection badge field, link form and webhook details UI.
4. **US2 pushes (P1)**: webhook route, inbound diff path, branch verification, ordering lock, images, authorship revisions, own-commit skip.
5. **US3 outbound (P2)**: document processor, outbound task, `OKFHelper` email option, conflict copies, `documentInfo`, document notices.
6. **US4 status (P2)**: runs endpoint, sync panel, public share badge, websocket badge refresh on `gitLinks.sync`.
7. **US5 manage (P3)**: update with origin/token rule, rotate, take over, delete, owner processor, collection processor, admin settings page, cleanup cron.
8. **Hardening**: SC-006 secret-leak tests across presenters/events/logs, limit tests, concurrency tests, `yarn tsc`, `yarn lint`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
