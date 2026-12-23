# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

## Summary

Link a collection to one folder on a Git repository and synchronize Markdown, attachments, hierarchy, and document identity between Outline and the selected branch. Implement a provider-neutral Git Smart HTTP client for fetch/read/commit/push, provider-specific notification verification, durable link and run records, and ordered Bull work per link. Reuse Outline’s document conversion, update, move, archive, collaboration, authorization, and presentation patterns.

## Technical Context

**Language/Version**: TypeScript on the repository’s supported Node.js 22.23.5, 24.22.3, or 26.13.1 lines.

**Primary Dependencies**: Koa RPC routes, Sequelize with sequelize-typescript, PostgreSQL, Redis, Bull, React, MobX, ProseMirror/Yjs, existing `DocumentConverter`, attachment helpers, and the system Git executable invoked from Node without a shell. No new Git provider SDK is required; Git Smart HTTP provides common fetch and push behavior.

**Storage**: PostgreSQL models and migrations for Git links, per-file document mappings, and sync runs; encrypted binary fields for repository credentials and webhook signing secrets following `IntegrationAuthentication`.

**Testing**: Vitest with collocated server, shared, and app tests. Validate provider transport and signature units, transaction and queue behavior, API authorization, document reconciliation, public/private presentation, collaboration updates, and end-to-end sync scenarios. Use existing migration and type/lint workflows.

**Target Platform**: Outline web application and Koa/worker services on supported Node.js deployments; Git executable available to workers. Git repositories are accessed over HTTPS Git Smart HTTP, including private network Git hosts.

**Project Type**: React/TypeScript web application with Koa API, worker services, and shared editor/conversion code.

**Performance Goals**: Preserve spec outcomes: median push-to-Outline under 15 seconds and at least 95% of changes visible on the other side within 60 seconds under normal service conditions. Process one link’s sync work serially and avoid loading repository blobs outside the selected folder unless required for referenced assets.

**Constraints**: Exactly one active link per collection; one selected branch and repository folder; bounded recent run history; no credentials or webhook secrets in public/readable status or diagnostics; no trusted content from webhook bodies; per-link ordering and idempotency; preserve existing document identity and access rules; allow private unicast repository hosts while preventing redirects or DNS changes from escaping validated destination policy through a per-run pinned HTTPS egress proxy.

**Scale/Scope**: Initial release covers GitHub, GitLab, Gitea, and Git Smart HTTP-compatible servers; Markdown and referenced images in one folder per collection; two-way and Git-only modes; sync history and status. Proprietary provider APIs without Git Smart HTTP and arbitrary non-Markdown assets are out of scope.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders and defines no ratified principles or gates. No constitution violations can be evaluated from that file. This plan follows the repository instructions: reuse existing TypeScript/React/Koa/Sequelize/Bull conventions, validate through Zod, keep routes thin, use transactions and after-commit optional scheduling, preserve collection authorization, encrypt secrets, and add focused Vitest coverage during implementation.

**Gate before research**: PASS — no enforceable project-specific constitution gates are present; feature requirements are implementable within the current monorepo structure.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── git-sync-api.yaml
```

### Source Code (repository root)

```text
server/
├── commands/                 # Link management, inbound reconciliation, outbound commit orchestration
├── converters/               # Existing DocumentConverter; add Git front matter/path conversion as needed
├── middlewares/              # Existing raw-body webhook validation pattern
├── migrations/               # GitLink, GitFileLink, and GitSyncRun schema changes
├── models/                   # GitLink, GitFileLink, GitSyncRun; associations and encrypted fields
├── policies/                 # Git-only document write restriction and link management authorization
├── presenters/               # Secret-free status and manager-only link configuration
├── queues/tasks/             # Ordered inbound/outbound Git sync tasks
├── routes/api/               # Link management and sync status RPC endpoints
├── routes/webhooks/          # Provider notification endpoint
└── utils/                    # Git transport, URL/egress validation, provider signature adapters
app/
├── models/                   # Git link and sync status client models
├── stores/                   # Link/status fetch and mutation state
├── components/Collection/    # Link setup and management controls
├── scenes/Collection/        # Sync badge and history panel
└── scenes/Shared/            # Secret-free public collection status
shared/
├── schema/                   # Shared API payload types as appropriate
└── types/                    # Shared Git link, run, and direction enums/types
```

**Structure Decision**: Use the existing monorepo divisions. Keep Git transport and reconciliation in server modules, expose them through existing RPC and webhook routing, and use the existing app collection UI, model/store, and shared type patterns. Add a dedicated model for each persisted Git concept instead of putting secret configuration or run history into `Collection` JSON.

## Phase 0: Outline & Research

Research decisions and tradeoffs are recorded in [research.md](./research.md). The principal choices are native Git Smart HTTP transport behind a narrow client boundary, encrypted credentials, provider-specific signed webhook validation, canonical repository reads, and serialized Bull jobs per link.

## Phase 1: Design & Contracts

- [Data model](./data-model.md) specifies link configuration and lifecycle, per-file identity/checkpoint mapping, run history, validation, and state transitions.
- [API contract](./contracts/git-sync-api.yaml) records manager RPC operations, reader status, workspace feature control, and the unauthenticated-but-verified provider notification surface.
- [Quickstart](./quickstart.md) gives implementers runnable validation scenarios and expected outcomes.

## Constitution Check (post-design)

**Gate after design**: PASS — the design uses established repository layers and keeps cross-cutting behavior explicit. The extra Git file mapping and sync-run tables are required for stable document identity, compare-and-write conflict handling, ordered processing, and visible diagnostics. Credentials and signing secrets use encrypted fields, webhook payloads remain non-authoritative, and status presenters omit secrets. Private-repository access is scoped to the supplied repository host and enforced by a per-run pinned HTTPS egress proxy; no global private-address allowlist is changed.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `GitFileLink` mapping table | Tracks stable Outline identity, repository path, and last synchronized blob for moves, deletes, and conflict detection. | Inferring solely from front matter loses checkpoint/path state for legacy files and complicates safe deletion/reconciliation. |
| `GitSyncRun` history table | Makes progress, commit, timings, and safe diagnostics available to readers without server logs. | Storing only a latest status on `GitLink` cannot satisfy recent-run history or distinguish concurrent/failed attempts. |
