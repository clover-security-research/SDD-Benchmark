# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link one Outline collection to a folder of an HTTPS Git repository and sync both ways using OKF (Markdown with YAML front matter). The feature ships as a new server/client plugin, `plugins/gitsync`, following the existing plugin conventions (`plugin.json`, `server/index.ts` registering `Hook.API`, `Hook.Task`, `Hook.Processor`, and a `client/` settings UI). Inbound: a per-link authenticated webhook enqueues an ordered, idempotent `GitSyncInboundTask` that fetches files at the pushed commit through the provider's HTTPS API (or smart-HTTP raw fetch for generic servers), parses OKF, and applies changes through the existing `documentCreator` / `documentUpdater` / `documentMover` commands scoped to the linked collection. Outbound: a debounced processor on document events commits OKF files to the branch. Secrets are stored with the existing `@Encrypted` column decorator and are write-only. Network access reuses `server/utils/fetch.ts` with a per-host, workspace-admin-approved allow-list layered on the operator's `ALLOWED_PRIVATE_IP_ADDRESSES`. No server-wide configuration is required.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (as in repo `package.json`), React 18 frontend

**Primary Dependencies**: Koa + `koa-router` (plugin API hook), Sequelize + `sequelize-typescript`, MobX stores, styled-components, `js-yaml` (already used by `OKFHelper`), Bull queues via `BaseTask`/`BaseProcessor`, existing `server/utils/fetch.ts` (SSRF-guarded), `server/utils/crypto.ts` (`safeEqual`), `RateLimiter`. No new runtime Git binary: provider REST APIs (GitHub, GitLab, Gitea) plus a generic Git smart-HTTP/contents fallback.

**Storage**: PostgreSQL (new tables `git_links`, `git_sync_runs`, `git_document_syncs`; new `Team` preference keys) and Redis (`Redis.ephemeralClient` for debounce keys, per-link ordering lock and webhook rate limits).

**Testing**: Vitest (`yarn test <file>`); collocated `*.test.ts`; server tests using `vi.mock` start with `// @vitest-isolate true`; network faked with `nock`-style mocks already used in plugin tests.

**Target Platform**: Linux server (self-hosted or cloud) plus the responsive web client.

**Project Type**: Web application, monorepo plugin (`plugins/gitsync/{server,client,shared}`) with small touches in `server/models`, `server/migrations`, `shared/types.ts`, and `app/` collection scenes.

**Performance Goals**: Median push visible ≤15 s, p95 ≤60 s; outbound edit in Git ≤90 s p95 (SC-001, SC-002); first import of 500 files ≤5 min (SC-003).

**Constraints**: Webhook endpoint unauthenticated at session level but authenticated by per-link secret (FR-007); constant-time compare; payload size limit; uniform failure response; no secret ever returned, logged or placed in errors (SC-005); changes confined to the linked collection (FR-014); ordered per-link processing; HTTPS only.

**Scale/Scope**: One link per collection; repositories up to ~500 files at first import, processed in batches; thousands of links per workspace tolerated because each push is a queued task.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no project-specific Spec Kit principles to gate against. The binding rules are therefore taken from the repository's `AGENTS.md`, which the plan is checked against:

| Rule (AGENTS.md) | Status |
|---|---|
| Plugin/monorepo structure, thin API routes, commands for multi-model logic | Pass: routes call `GitSyncService`/commands |
| Policies in `server/policies`, authenticated middleware, verify permissions | Pass: `gitLink` policy requires collection `update`/manage; webhook is the one secret-authenticated route |
| Validation middleware + schemas, presenters | Pass: zod schemas in `plugins/gitsync/server/api/schema.ts`, presenters omit secrets |
| Transactions for multi-table ops; indexes; afterCommit non-fatal scheduling | Pass (see data-model) |
| Rate limiter on sensitive endpoints; constant-time compare | Pass |
| `Redis.ephemeralClient` for request-path locks/limits | Pass |
| Untrusted bodies: limits while consuming | Pass: capped streaming reads for webhook body and fetched files |
| Document events, `DocumentHelper.applyToState` for collaborative state | Pass: Git updates go through `documentUpdater` so live editors update |
| Tests collocated; no new test dirs | Pass |
| No new `.md` except Spec Kit docs | Pass |

Gate result: PASS. Re-checked after Phase 1 design (data model, contracts): still PASS. No Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # RPC endpoints, authz, presenters
│   ├── webhook.md       # inbound webhook auth + payload handling
│   └── okf-file.md      # on-disk file format and path rules
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/gitsync/
├── plugin.json
├── shared/
│   └── types.ts                      # GitProvider, GitDirection, GitLinkStatus enums
├── server/
│   ├── index.ts                      # PluginManager.add: API, Tasks, Processors
│   ├── env.ts
│   ├── api/
│   │   ├── gitLinks.ts               # info/create/update/delete/test/rotate/takeover/runs
│   │   ├── webhook.ts                # POST /gitsync.webhook/:linkId (secret auth)
│   │   ├── schema.ts
│   │   └── *.test.ts
│   ├── providers/
│   │   ├── GitProvider.ts            # abstract: authenticate webhook, parse push, list/read files, commit
│   │   ├── GitHubProvider.ts
│   │   ├── GitLabProvider.ts
│   │   ├── GiteaProvider.ts
│   │   └── GenericProvider.ts
│   ├── lib/
│   │   ├── GitFetch.ts               # guarded fetch: single host, no cross-host redirects, host allow-list, size caps
│   │   ├── GitPaths.ts               # path normalisation / folder confinement
│   │   ├── OKFFile.ts                # parse/serialise OKF files (wraps OKFHelper)
│   │   ├── Redaction.ts              # strip credentials from URLs, errors, excerpts
│   │   └── AuthorResolver.ts         # commit author -> member or "via Git"
│   ├── commands/
│   │   ├── gitLinkCreator.ts
│   │   ├── gitLinkTakeover.ts
│   │   └── gitSyncApplier.ts         # apply inbound changes, confined to collection
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts     # ordered per link, idempotent by commit
│   │   ├── GitSyncOutboundTask.ts    # debounced commit of one document
│   │   └── GitSyncFullImportTask.ts  # first import / resync, batched
│   └── processors/
│       ├── GitSyncOutboundProcessor.ts   # documents.* events -> debounced outbound
│       └── GitSyncOwnerProcessor.ts      # users.suspend/delete, collections.delete/archive, teams.update
└── client/
    ├── Settings/GitSyncSettings.tsx      # Features: toggle + approved private hosts
    ├── components/GitLinkForm.tsx
    ├── components/GitSyncBadge.tsx       # visible to readers and share visitors
    └── components/GitSyncPanel.tsx       # manager-only runs / webhook / errors

server/models/GitLink.ts, GitSyncRun.ts, GitDocumentSync.ts
server/migrations/<timestamp>-create-git-sync.js
server/policies/gitLink.ts
server/presenters/gitLink.ts
shared/types.ts                           # TeamPreference.GitSyncEnabled, GitSyncApprovedHosts; event names
app/stores/GitLinksStore.ts, app/models/GitLink.ts
```

**Structure Decision**: Single plugin (`plugins/gitsync`) so the feature can be disabled by removing the plugin and follows how `github`, `gitea` and `webhooks` are packaged. Models, migration, policy and presenter live in core `server/` directories because Outline keeps those centralised and the share/collection presenters need the public badge data.

## Complexity Tracking

No constitution violations. Noted decision of scope: a new plugin and three tables are the minimum to meet FR-001..FR-029; reusing `Integration` rows was rejected (see research.md R3).
