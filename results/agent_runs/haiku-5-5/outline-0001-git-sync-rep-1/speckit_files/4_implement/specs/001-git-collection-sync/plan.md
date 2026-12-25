# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-collection-sync/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is in [research.md](research.md). Phase 1 outputs are in [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Link one Outline collection to one folder of one branch of a Git repository (GitHub, GitLab, Gitea, or any Git server) and keep the two in sync in both directions. Inbound pushes arrive at a per-link webhook. Each push is stored durably, then applied in order to Outline documents, using the existing import, update and Y.js collaboration paths. Outbound Outline edits are debounced to 60 seconds per document and committed to the branch, using the editor as author and "Outline" as committer. Conflicts are kept as sibling `.outline-conflict.md` files. Document identity is carried by an `outline_id` front matter key, so renames and moves keep history. The feature is built into the core, not as a plugin, and is controlled by a workspace toggle that defaults to on.

The technical approach is documented in [research.md](research.md). The main decisions are: pure-JavaScript git transport through the existing SSRF-aware HTTP path (R1), private-network access by opt-in without operator configuration (R2), a Postgres-backed ordered queue per link (R3), provider signature verification (R5), and blob-based conflict detection (R11).

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js as pinned in `package.json`, React 18 for the client

**Primary Dependencies**: Koa with the RPC-style `/api` routes, Sequelize with `sequelize-typescript` models, Bull queues on Redis, Y.js and the Prosemirror-based editor in `shared/editor`, MobX stores in `app/stores`, styled-components, `zod` for request schemas, `js-yaml` (existing) for front matter, and `isomorphic-git` (new, see R1)

**Storage**: PostgreSQL (three new tables: `collection_git_links`, `git_sync_runs`, `document_git_files`, see [data-model.md](data-model.md)), Redis for ephemeral per-link locks and rate limits (`Redis.ephemeralClient`)

**Testing**: Vitest with colocated `*.test.ts` files. Mocked Git transport. End-to-end runs with the `verify-outline` skill (see [quickstart.md](quickstart.md))

**Target Platform**: Linux server (web, API and worker services) and modern browsers, including responsive mobile layouts

**Project Type**: Web application (monorepo with `app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Inbound push visible within 60 seconds, median under 15 seconds (FR-018, SC-001). Outbound edit on the branch within 90 seconds, 95th percentile (SC-002). Webhook response under 500 ms, since processing is asynchronous.

**Constraints**: No change to the server configuration needed for private-network Git servers (FR-005, SC-010). Tokens and webhook secrets encrypted at rest and never returned after save (FR-038). Queued pushes never dropped while the link is active (FR-017). No Outline change lost when a commit fails (FR-032). Unverified generic claims ignored (FR-014).

**Scale/Scope**: One link per collection, one folder per link, one branch per link (Assumptions). Repositories are expected to hold up to several thousand Markdown files under the folder. Larger repositories are out of v1 performance scope and must be measured before release.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no principles to check against. The gates below are the repository rules from `AGENTS.md` that apply to this feature. They were evaluated against the design.

| Rule (AGENTS.md) | Design | Status |
|------------------|--------|--------|
| Sequelize models in `server/models/`, migrations via the Sequelize CLI | Three models and three migrations (data-model.md) | Pass |
| Transactions for multi-table work, indexes for queries | Run and mapping writes in transactions. Indexes listed in data-model.md | Pass |
| Presenters for API responses, thin routes, logic in commands | `server/presenters/collectionGitLink.ts`, logic in `server/commands/gitSync*` | Pass |
| Cancan policies for authorization | Manage and read checks in `server/policies/collectionGitLink.ts` (contracts) | Pass |
| Secrets encrypted, not logged | `@Encrypted` on token, webhook secret and repository URL with credentials. Credential stripping before log and sync panel (FR-040) | Pass |
| Webhook and provider verification with constant-time comparison | R5. `crypto.timingSafeEqual` for all provider checks | Pass |
| Rate limiter on sensitive endpoints | Webhook and `testConnection` use `rateLimiter` | Pass |
| Redis `ephemeralClient` for locks | Per-link lock in R3 | Pass |
| Delayed or dependent background work scheduled after commit, non-fatal | Outbound scheduling and webhook drain scheduled in `afterCommit` (R10, contract) | Pass |
| Use `Promise.allSettled` for parallel requests in retryable tasks | Git fetch and blob reads in a run are batched with `Promise.allSettled`; a failed request never overlaps the retry (R1, runs) | Pass |
| Bulk deletions load each model and delete with request context | Unlink and link removal delete mappings per document, so downstream processors see the events (FR-039) | Pass |
| Editor changes from remote edits must not write back | Git→Outline changes go through `documentUpdater` and `applyToState` on the server. No editor plugin writes changes in `appendTransaction` | Pass |
| Post-load use of model `id` after slug input | Endpoints accept UUIDs for `collectionId` and link `id`. Slugs are resolved first and the canonical `id` is used afterwards | Pass |
| No new Markdown files, except Spec Kit documents | Only Spec Kit documents under `specs/` are created, as the user instructed | Pass (scope exception recorded) |
| `GitSync` preference controls the feature | Toggle in `TeamPreference` (R13), default on | Pass |

**Result**: No gate fails. The unfilled constitution is noted as a follow-up in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-collection-sync/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output
├── data-model.md                 # Phase 1 output
├── quickstart.md                 # Phase 1 output
├── contracts/
│   ├── collection-git-links-api.md   # Authenticated RPC endpoints
│   └── git-webhook.md                # Public webhook receiver
├── checklists/
│   └── requirements.md           # Spec quality checklist
└── tasks.md                      # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
server/
├── models/
│   ├── CollectionGitLink.ts          # Link, encrypted secrets, owner, pause state
│   ├── CollectionGitLink.test.ts
│   ├── GitSyncRun.ts                 # Durable queued run with per-link sequence
│   ├── DocumentGitFile.ts            # Document to repository path mapping, pending commit time
│   └── index.ts                      # Register the new models
├── migrations/
│   ├── <ts>-add-collection-git-links.js
│   ├── <ts>-add-git-sync-runs.js
│   └── <ts>-add-document-git-files.js
├── policies/
│   ├── collectionGitLink.ts          # read/manage abilities for the link
│   └── collectionGitLink.test.ts
├── presenters/
│   └── collectionGitLink.ts          # Public shape, secrets stripped, owner included
├── routes/api/collectionGitLinks/
│   ├── collectionGitLinks.ts         # Thin RPC handlers for the link API
│   ├── collectionGitLinks.test.ts
│   ├── schema.ts                     # zod request schemas
│   └── index.ts
├── commands/
│   ├── gitLinkCreator.ts             # Create link, test connection, enqueue first import
│   ├── gitLinkUpdater.ts             # Update, rotate token, take over, unlink
│   ├── gitSyncRunProcessor.ts        # Drain queued runs in order under the per-link lock
│   ├── gitInboundApplier.ts          # Apply commits from a push or import (add, modify, remove)
│   ├── gitOutboundCommitter.ts       # Commit due documents with conflict rule and retry
│   ├── gitDocumentMover.ts           # Apply Outline moves and archives to paths
│   ├── *.test.ts                     # Colocated tests for each command
├── queues/
│   ├── processors/
│   │   ├── GitSyncDocumentProcessor.ts   # Listens for document events, marks pendingCommitAt
│   │   └── GitSyncDocumentProcessor.test.ts
│   └── tasks/
│       ├── GitSyncDrainTask.ts       # Drain one link's queued runs
│       ├── GitSyncOutboundTask.ts    # Commit due documents for one link
│       └── GitSyncDrainTask.test.ts
├── utils/git/
│   ├── client.ts                     # isomorphic-git wrapper; HTTP through utils/fetch.ts
│   ├── provider.ts                   # Provider detection and signature verification (R5)
│   ├── provider.test.ts
│   ├── frontMatter.ts                # Parse and write YAML front matter, outline_id
│   ├── frontMatter.test.ts
│   ├── pathMapping.ts                # Document tree to repository path, index.md, collisions
│   ├── pathMapping.test.ts
│   ├── redact.ts                     # Strip tokens and embedded credentials from errors and URLs
│   └── redact.test.ts
├── routes/api/collectionGitLinks/
│   └── webhook.ts                    # POST collectionGitLinks.webhook/:linkId, raw body (public, signed or verified)
└── test/ or __mocks__/
    └── gitTransport.ts               # Fake Git transport for unit tests

shared/
├── types/
│   └── collectionGit.ts              # Enums, link and run shapes shared with the client
└── types/team.ts                     # Add TeamPreference.GitSync

app/
├── models/
│   └── CollectionGitLink.ts          # MobX model
├── stores/
│   └── CollectionGitLinksStore.ts    # Fetch via CoalescedFetch, actions for mutations
├── scenes/CollectionGit/
│   ├── CollectionGitSettings.tsx     # Form: provider, URL, token, branch, folder, direction
│   ├── CollectionGitSettings.test.tsx
│   └── CollectionGitSyncPanel.tsx    # Runs, webhook address, owner, last error, Take over
├── components/
│   ├── GitSyncBadge.tsx              # "Synced with Git" badge, public-share safe
│   └── GitConflictNotice.tsx         # Conflict notice on documents
└── ...                               # Wiring in existing collection settings and header
```

**Structure Decision**: This is a web application in the existing monorepo. The server work goes into the directories the architecture document already defines (models, migrations, policies, presenters, routes, commands, queues, utils). Git-specific helpers go into `server/utils/git/`. The client goes into `app/scenes/CollectionGit/` with shared components in `app/components/`. Shared types go into `shared/types/`. No new top-level directory and no plugin, because the feature changes core collection and document flows (R14).

## Key Design Notes

1. **Inbound path**: webhook → `GitSyncRun` (queued, durable) → drain task → `gitInboundApplier` → `documentUpdater` / `documentCreator` / `documentMover` → Y.js state via `DocumentHelper.applyToState`. Each run records commits, files changed, warnings and errors.
2. **Outbound path**: document events → `GitSyncDocumentProcessor` sets `pendingCommitAt` (in `afterCommit`) → `GitSyncOutboundTask` commits all due documents in one commit. Commit author is the editor. Committer is "Outline". The commit SHA is recorded so the echo webhook is skipped (R4).
3. **Push race**: if the branch moved during an outbound commit, the commit is rebuilt on the new head and pushed again. The rebuild retries until the push succeeds or the retry budget is exhausted, and a remaining failure is recorded in the sync panel (FR-032).
4. **Authority**: the owner's status and manage permission are checked before every write. A failed check sets `paused` and writes nothing (R12).
5. **Secrets**: the repository URL, token and webhook secret are encrypted. The display URL, error objects and log lines pass through `redact.ts`.

## Complexity Tracking

> No constitution violations to justify. The table records deliberate complexity that the spec requires.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three new tables (link, run, mapping) | Durable ordered queue (FR-017, Story 9), per-document identity and debounce (FR-020, FR-027), and per-link secrets with one link per collection | Storing everything on `Collection` would mix secrets into a hot table and cannot hold a per-document mapping or a durable queue |
| Own queue table alongside Bull | Ordering per link and a queue that is visible and survives a disabled workspace toggle | Bull jobs are not ordered per key and cannot be inspected by the sync panel |
| Opt-in private network access in the link path (R2) | FR-005 and SC-010 require it with no server configuration change | Requiring `ALLOWED_PRIVATE_IP_ADDRESSES` violates the spec. Mitigated by manager-only URL setting, a recorded host and blocked metadata addresses |
