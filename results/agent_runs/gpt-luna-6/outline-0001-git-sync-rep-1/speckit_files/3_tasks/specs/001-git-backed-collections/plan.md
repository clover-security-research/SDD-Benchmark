# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Add a Git link to a collection and process repository and Outline changes through a durable, ordered sync pipeline. A Git transport adapter will use Git smart HTTP for GitHub, GitLab, Gitea, and compatible servers. Existing Open Knowledge Format (OKF) and document commands will handle content conversion and persistence. New link, sync-run, and document-path mapping records will retain configuration, ordering, status, conflict bases, and identity. Credentials and webhook secrets will be encrypted at rest and excluded from presenters. Workspace preferences and collection policies will govern whether links can be created and whether linked documents can be edited.

## Technical Context

**Language/Version**: TypeScript on Node.js 22.23.5 or later, following the Node engine range in `package.json`; React/TypeScript frontend.

**Primary Dependencies**: Koa RPC routes, Sequelize ORM, Bull task queue, React, MobX, ProseMirror/Yjs. Add a provider-neutral Git smart HTTP client (`isomorphic-git`) behind a server-only adapter; implement provider-specific webhook validation in the integration layer.

**Storage**: PostgreSQL for Git links, sync runs, and document mappings; Redis/Bull for asynchronous work; temporary bounded filesystem storage for Git object and working data.

**Testing**: Vitest, with collocated server and app tests. Use a local Git HTTP fixture and mocked provider webhook deliveries for deterministic integration scenarios.

**Target Platform**: Outline web application and Koa workers for self-hosted and cloud deployments. Repository connections may target reachable private-network Git servers.

**Project Type**: Full-stack monorepo web application.

**Performance Goals**: Median inbound push-to-Outline visibility under 15 seconds; 95% routine changes visible on the other side within 60 seconds; debounce outbound document updates over a 60-second quiet window as specified.

**Constraints**: Serialize sync work per link and allow independent links to proceed concurrently. Validate provider signatures on raw request bytes before parsing. Bound Git object, tree, file, image, response, and diagnostic sizes. Preserve document identity and history on moves. Prevent credential disclosure in URLs, logs, presenters, public shares, and errors. URL validation must support RFC1918 destinations while rejecting loopback, link-local, and cloud metadata targets and validating redirects.

**Scale/Scope**: One repository folder per collection. Process only Markdown documents and referenced images. Persist short safe run summaries rather than full webhook payloads or repository contents. Apply per-link sequencing and per-file mapping; avoid repository-wide checkout where the Git client supports fetching only the required branch/history.

## Constitution Check

The checked-in constitution at `.specify/memory/constitution.md` is an unfilled template with no ratified principles or gates. No constitution-defined gate can be evaluated from it. The applicable repository instructions and architecture impose the following design checks; the plan passes them:

- **Type and layering**: TypeScript, shared types only for client-visible contracts, server business logic in commands/models, thin Koa RPC routes, and named React components.
- **Authorization**: CanCan policies guard link management and document mutations; handlers authorize before reading or changing protected records. From Git only is enforced in both UI and server policies.
- **Persistence and asynchronous work**: Sequelize models and migrations own durable state. Sync jobs are queued after transaction commit, protected by per-link ordering/locking, and record failures without advancing the successful sync base.
- **Realtime document updates**: Inbound updates use existing document commands and save/context paths so revisions, activities, notifications, and websocket events are produced.
- **Security**: Encrypt access tokens and webhook secrets; verify raw provider payloads with constant-time comparisons; redact diagnostics; bound untrusted data; validate remote URLs and redirects while supporting private Git servers.

No unjustified constitution violation is identified. Re-check after design: **PASS**, subject to implementation tests for policy enforcement, delivery idempotency/order, credential redaction, bounded reads, and document mutation behavior.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── git-sync.md
```

### Source Code (repository root)

```text
shared/
├── types/team.ts                         # Git sync workspace preference
└── constants.ts                          # Preference default

server/
├── commands/                             # Link lifecycle and inbound/outbound sync commands
├── migrations/                           # Git link, run, and document mapping schema
├── models/                               # GitLink, GitSyncRun, GitDocumentLink
├── policies/collection.ts                # Link management and From Git only write policy
├── presenters/                           # Safe link, status, and collection projections
├── queues/tasks/                         # Git fetch/apply/push tasks
├── routes/api/git/                       # Authenticated Git link RPC routes and schemas
├── routes/api/index.ts                   # Mount Git link RPC routes
└── routes/gitWebhooks.ts                 # Raw-body signed push receiver

app/
├── models/ and stores/                   # Git link/status models and fetch/update state
├── scenes/Collection/                    # Link controls, status badge, and sync panel
├── scenes/Shared/Collection.tsx          # Safe public-share Git status
└── scenes/Settings/Security.tsx           # Workspace Git sync enablement
```

Tests should be colocated with their implementations under `server/`, `app/`, and `shared/`. Exact filenames and task decomposition belong to the separately run task-generation step.

**Structure Decision**: Use the existing full-stack monorepo layout. Git behavior belongs in server commands, Sequelize models, Koa routes, and Bull tasks. The frontend adds collection-level controls and status using the existing collection scenes and stores. Shared code contains only typed preference and presenter contracts; repository IO and credentials remain server-only.

## Complexity Tracking

No constitution-defined violations require justification. The three persistence records separate collection configuration, ordered attempts, and document-to-path conflict state because each has a distinct lifecycle and query pattern. The Git transport dependency is selected to support generic smart HTTP remotes without requiring the host to install a native Git executable; it stays behind an adapter so it can be replaced if implementation validation finds compatibility or performance limits.
