# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Add a Git link to one Outline collection and repository folder. A provider-neutral Git repository adapter will support GitHub, GitLab, Gitea, and compatible servers through HTTPS APIs. A dedicated queue workflow will import and reconcile OKF Markdown files, preserve document identity through their `resource` front matter, and send two-way Outline changes back to Git with conflict copies when the remote file has advanced. New Sequelize records will hold the link, remote-file mapping, and sync-run history; encrypted columns will protect repository tokens and webhook secrets. Existing collection/document permissions, model commands, revisions, Yjs collaboration updates, attachment processing, presenters, and collection UI patterns remain the integration points.

## Technical Context

**Language/Version**: TypeScript, strict mode; Node.js 22.23.5+ (repository engine range also permits later even-numbered Node releases).

**Primary Dependencies**: React 19, Koa 3, Sequelize 6 with sequelize-typescript, PostgreSQL, Redis, Bull 4, ProseMirror/Yjs, Zod, and Vitest. Reuse the existing `octokit` dependency where useful; no new Git dependency is required by this design.

**Storage**: PostgreSQL for Git links, per-file mappings, run history, workspace preferences, and existing Outline documents/revisions; Redis/Bull for asynchronous, retried sync jobs and debounce scheduling; existing attachment storage for imported images. Repository credentials and webhook secrets use the `@Encrypted` model decorator over BLOB columns.

**Testing**: Vitest. Add collocated unit and server route/model/task tests, plus provider contract and database-backed reconciliation tests. The specific scenarios and commands are listed in [quickstart.md](quickstart.md).

**Target Platform**: Outline web application and Koa worker services in cloud or self-hosted deployments; outbound HTTPS access to the configured Git server is required.

**Project Type**: TypeScript monorepo web application with React client, Koa/RPC API, Bull workers, and PostgreSQL persistence.

**Performance Goals**: Meet SC-001 and SC-002: p95 push-to-visible latency below 60 seconds and median below 15 seconds. Outbound changes debounce for 60 seconds by default. Use provider pagination, bounded content/image reads, idempotent jobs, and per-link serialization so repository size does not create unbounded memory use or stale overwrites.

**Constraints**: One Git link and repository folder per collection; HTTPS only; configured branch/folder scoping; credentials and secrets never appear in reader-facing presenters, logs, or run errors; webhook requests enqueue work and return without importing inline; stage and validate a complete change set before applying it; disablement must block link creation and queued/new activity; existing collection/document policies remain authoritative.

**Scale/Scope**: One collection per Git link with paginated repository tree/content access and one mapping per synchronized Markdown path. Queue workers process a link serially and coalesce redundant notifications by refreshing the configured branch head. Sync runs and metrics are indexed and bounded by retention policy; metric tags use provider, direction, and result, not workspace/link/document identifiers.

## Constitution Check

The project constitution at `.specify/memory/constitution.md` is an unedited Spec Kit placeholder and defines no project principles or gates. No constitution gate can be evaluated from that file. This plan follows the supplied repository instructions: strict TypeScript, existing React/Koa/Sequelize/Bull/Vitest conventions, encrypted secret columns, authorization before data access, transactional persistence, safe `afterCommit` queue scheduling, no hand-written translation entries, and tests for critical model, authorization, queue, and document mutation behavior.

**Gate result**: No constitution violations identified; the placeholder constitution provides no additional requirements. Re-evaluate after design: pass, with the same limitation.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── git-sync-api.md
```

### Source Code (repository root)

```text
shared/types/team.ts                         # Git sync workspace preference
shared/types/gitSync.ts                      # Shared Git link, status, and run contracts
server/env.ts                                 # Deployment allowlist for private/self-hosted Git hosts
server/models/GitLink.ts                     # Link, encrypted secrets, provider/config state
server/models/GitLinkFile.ts                 # Remote path ↔ Outline document and base commit/blob mapping
server/models/GitSyncRun.ts                  # Inbound/outbound run history and diagnostics
server/models/index.ts                       # Register new Sequelize models
server/migrations/<timestamp>-create-git-sync-tables.js
server/routes/api/gitLinks/                  # Authenticated manager API and schemas
server/routes/webhooks/gitSync.ts            # Provider webhook verification and enqueue
server/routes/index.ts                       # Mount webhook route before app catch-all
server/commands/gitLinkCreator.ts             # Validate, persist, and start initial import
server/commands/gitLinkUpdater.ts             # Update settings, take over, unlink
server/commands/gitSyncReconciler.ts          # Stage and transactionally apply a branch delta
server/services/git/                          # Provider-neutral interface and GitHub/GitLab/Gitea adapters
server/queues/tasks/GitSyncTask.ts             # Serialized inbound reconciliation
server/queues/tasks/GitOutboundTask.ts         # Debounced outbound commits/conflict copies
server/presenters/gitLink.ts                  # Reader-safe status and manager-only fields
server/policies/                               # Collection manager authorization for link operations
server/editor/ or server/commands/             # From-Git-only edit rejection and internal attribution flow
app/models/GitLink.ts                          # Client model
app/stores/GitLinksStore.ts                    # API-backed link/run state
app/scenes/Collection/components/              # Git badge and sync panel
app/components/Collection/                     # Link creation/editing and connection-test UI
app/scenes/Settings/                            # Workspace administrator toggle
```

The paths above identify the intended feature boundaries; follow local naming or registration conventions where an exact module name differs. Keep provider payload parsing separate from repository operations and keep Git sync logic out of the existing general-purpose collection routes/import pipeline.

**Structure Decision**: Extend the existing monorepo in place. Keep persistence and reconciliation on the server, shared wire types in `shared/types`, and link/status UI in the existing collection and settings surfaces. Add a dedicated authenticated `gitLinks` API namespace and an unauthenticated-but-signature-verified webhook route. Reuse the OKF helper for output format, existing document commands/model hooks for content/tree/archive changes, and attachment helpers for images; the current ZIP import pipeline is not the synchronization engine.

## Complexity Tracking

No constitution violations require justification. The three persistence entities and provider adapter layer are required to preserve stable document identity, idempotent ordered reconciliation, and provider portability; collapsing them into collection JSON or the generic import tables would lose queryable run history and per-file synchronization state.
