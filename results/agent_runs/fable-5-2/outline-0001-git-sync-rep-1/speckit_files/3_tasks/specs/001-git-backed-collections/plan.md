# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Link one Outline collection to one folder on one branch of a Git repository (GitHub, GitLab, Gitea, or any HTTPS Git server) and keep the two in sync both ways using OKF files.

Technical approach, in short (details in [research.md](./research.md)):

- A new plugin, `plugins/gitsync`, owns the API, the push-notification endpoint, provider adapters, sync logic and background work. Models, migrations, the policy and shared types go in `server/` and `shared/`; the badge, panel, settings section and document notices go in `app/`.
- **Inbound** sync is state-based. A verified notification only triggers a run; the run reads the branch head and the folder tree from the repository, diffs blob IDs against stored document–file mappings, and applies only what differs. Content, commit and author always come from the repository.
- **Outbound** sync reacts to document events, waits 60 s, and commits OKF files conditionally on the file not having changed in Git; otherwise it writes a conflict copy.
- Sync acts with authority limited to the linked collection: every document query carries the link's workspace and collection, and no document permission of the owner or the credited member is consulted beyond "the owner can still manage this collection".
- All Git traffic goes through one host-pinned, redirect-controlled wrapper over the existing address-filtering `fetch`; private hosts need an admin approval stored per workspace; image downloads never reach private addresses.
- Changes from Git are marked with a new `AuthenticationType.GIT`, reusing the path that already marks API and MCP edits.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24, shared between server and client

**Primary Dependencies**: Koa and `@koa/router`, Sequelize with `sequelize-typescript`, Bull on Redis, zod, `js-yaml`, Yjs/Hocuspocus, React 19, MobX, styled-components. New: `isomorphic-git` (generic Git server adapter only)

**Storage**: PostgreSQL (four new tables, see [data-model.md](./data-model.md)); Redis for queues, the per-link mutex and rate limits; existing file storage for image attachments

**Testing**: Vitest, colocated `.test.ts` files; server tests that use `vi.mock` start with `// @vitest-isolate true`; outbound HTTP mocked at `@server/utils/fetch`

**Target Platform**: Linux server (self-hosted and multi-tenant cloud), web client responsive down to mobile

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: A change on either side visible on the other within 60 s at p95, pushes visible within 15 s at the median (SC-001); notification acknowledged before any repository request is made

**Constraints**: At most one commit per document per 60 s; runs for one link strictly serial; credentials never in URLs, logs, events, stored errors or API replies; private, loopback, link-local and metadata addresses governed by FR-029 to FR-033; no force pushes

**Scale/Scope**: Up to 5,000 Markdown files per linked folder; one link per collection; latest 20 runs kept per link; 12 API endpoints, 1 webhook endpoint, 4 provider adapters, 4 tables, about 8 client surfaces

No item is left as NEEDS CLARIFICATION; see [research.md](./research.md) for how each open point was decided.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates. The repository's checked-in `AGENTS.md` is the governing rule set and is used as the gate list.

| Gate (from `AGENTS.md`) | How the plan complies | Status |
|-------------------------|-----------------------|--------|
| Existing stack and structure; no new test directories; no new Markdown files outside Spec Kit's documents | Plugin plus core models, colocated tests; only `specs/` documents are Markdown | Pass |
| Thin routes, logic in commands and models, presenters for output, zod validation, policies for authorization | `plugins/gitsync/server/api` routes call commands; `server/policies/gitLink.ts`; audience-specific presenters | Pass |
| Canonical ID after slug-accepting parameters | Collection is loaded once; link stores and returns the UUID | Pass |
| Transactions for multi-table work; `afterCommit` with non-fatal scheduling for follow-up tasks | Link create/update/delete and each applied file are transactional; tasks scheduled with `scheduleOptional` after commit | Pass |
| Row locks: `NO_KEY_UPDATE`, `lock.of` with joins; indexes for queries | Link row locked for state changes; indexes listed in the data model | Pass |
| Replacing document content on the server uses `withTrailingNode` and `applyToState` under a row lock | Applier goes through `documentUpdater` / `DocumentHelper.applyMarkdownToDocument` | Pass |
| Bulk deletions that drive authorization or WebSocket processing delete per item with request context | Archiving removed files is per document with context | Pass |
| `sanitizeUrl`, user input sanitised, rate limiter on sensitive endpoints | Repository and *Open in Git* URLs validated server-side and sanitised when rendered; webhook, test, secret and public-info endpoints rate-limited | Pass |
| Untrusted response bodies limited while reading | Error excerpts, blobs, trees, packs and images are read under streamed caps | Pass |
| Do not treat `isExternalUrl` as proof a URL is downloadable | Image URLs must be absolute `http(s)` with a hostname | Pass |
| Secrets never in plain text; log sanitisation | `@Encrypted` columns in a separate table; `GitRedactor` applied before logging or storing | Pass |
| Credential-management routes are `AuthenticationType.APP` | Secret reveal and approved-host creation are APP-only | Pass |
| `Redis.ephemeralClient` for request-path rate limits and locks | Webhook rate limit uses the existing rate limiter; the per-link sync mutex is worker-side | Pass |
| Subscription-controlled emails check in `beforeSend` | Paused/failing emails reload the recipient and check access in `beforeSend` | Pass |
| React and MobX rules (stable props, `useComputed`, no `useLocation` in mounted layout, `CoalescedFetch`) | Badge reads a narrow computed value; the Git link store uses `KeyedCoalescedFetch` | Pass |
| JSDoc on exports, named exports, class member order, no `any`, UI strings in US English | Applied throughout; checked by `yarn lint` and `yarn tsc` | Pass |

**Initial gate**: Pass. **Post-design re-check**: Pass. Two additions to core were examined as possible deviations and judged consistent with existing practice: a new `AuthenticationType` value (the established way to mark non-app edits) and a one-line widening of the raw-body path matcher in `server/routes/api/index.ts`.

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
│   ├── webhooks.md
│   └── repository-files.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/gitsync/
├── plugin.json
├── server/
│   ├── index.ts                    # Registers API, processors, tasks, email templates when enabled
│   ├── env.ts                      # GIT_SYNC_ENABLED, GIT_SYNC_MAX_PACK_SIZE
│   ├── api/
│   │   ├── gitLinks.ts             # gitLinks.*, gitSyncRuns.list
│   │   ├── gitApprovedHosts.ts
│   │   ├── webhooks.ts             # POST gitSync.webhooks/:linkId
│   │   └── schema.ts
│   ├── providers/
│   │   ├── GitProvider.ts          # Interface: head, tree, blob, lastCommit, commit, test, verifyWebhook
│   │   ├── GitHubProvider.ts
│   │   ├── GitLabProvider.ts
│   │   ├── GiteaProvider.ts
│   │   └── GenericGitProvider.ts   # Smart HTTP via isomorphic-git
│   ├── lib/
│   │   ├── GitFetch.ts             # Host pinning, manual redirects, approved-host allow list
│   │   ├── RepositoryUrl.ts        # Parse, strip credentials, Open in Git URL
│   │   ├── GitRedactor.ts
│   │   ├── GitRequestError.ts      # Classified, sanitised errors
│   │   ├── OKFFile.ts              # Parse and serialise files, resolve references
│   │   ├── TreePlanner.ts          # Tree ↔ mapping diff, nesting, path allocation
│   │   └── WebhookVerifier.ts
│   ├── commands/
│   │   ├── gitLinkCreator.ts
│   │   ├── gitLinkUpdater.ts
│   │   ├── gitLinkDestroyer.ts
│   │   ├── gitLinkTakeOver.ts
│   │   ├── gitSyncApplier.ts       # Inbound: apply one run to the linked collection
│   │   ├── gitSyncCommitter.ts     # Outbound: build and push one commit
│   │   └── gitImageImporter.ts
│   ├── processors/
│   │   ├── GitSyncProcessor.ts     # Document events → outbound tasks
│   │   └── GitLinkOwnerProcessor.ts
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts
│   │   ├── GitSyncOutboundTask.ts
│   │   └── GitSyncReconcileTask.ts # Hourly
│   ├── presenters/
│   │   ├── gitLink.ts
│   │   └── gitSyncRun.ts
│   └── email/templates/
│       ├── GitLinkPausedEmail.tsx
│       └── GitLinkFailingEmail.tsx
└── client/
    ├── index.tsx                   # Hook.Settings: admin "Git sync" page
    ├── Icon.tsx
    └── Settings.tsx                # Approved hosts

server/
├── models/
│   ├── GitLink.ts
│   ├── GitLinkCredential.ts
│   ├── GitSyncRun.ts
│   ├── GitDocumentMapping.ts
│   ├── GitApprovedHost.ts
│   └── index.ts                    # Export the new models
├── migrations/                     # One migration per new table
├── policies/gitLink.ts             # read (collection readers), manage (collection update), approved hosts (admin)
├── commands/documentUpdater.ts     # Read-only guard for From Git only documents
├── commands/documentCollaborativeUpdater.ts   # Same guard
├── collaboration/AuthenticationExtension.ts   # Open read-only for such documents
├── presenters/document.ts          # gitSync field
├── presenters/revision.ts          # sourceMetadata.git
├── routes/api/index.ts             # Raw-body matcher accepts gitSync.webhooks/:linkId
└── types.ts                        # New event types

shared/
├── types/git.ts                    # Enums and API shapes
├── types/auth.ts                   # AuthenticationType.GIT
├── types/team.ts, constants.ts     # TeamPreference.GitSync, default on
├── types/attachments.ts            # SourceMetadata.git
└── validations.ts                  # GitSyncValidation

app/
├── models/GitLink.ts, GitSyncRun.ts
├── stores/GitLinksStore.ts
├── components/GitSync/
│   ├── GitSyncBadge.tsx            # Collection header, also on public shares
│   ├── GitSyncPanel.tsx            # Runs, owner, error, webhook details by role
│   ├── GitLinkForm.tsx             # Link, edit, test connection, visibility notice
│   ├── GitLinkTakeOverDialog.tsx
│   └── GitDocumentNotice.tsx       # Read-only and conflict notices
├── components/Collection/CollectionForm.tsx   # Git section entry point
├── scenes/Collection/components/Header.tsx    # Badge placement
├── scenes/Shared/Collection.tsx               # Badge on public share
├── scenes/Document/components/                # Notice, read-only, "via Git" in history
└── scenes/Settings/Security.tsx               # Workspace toggle
```

**Structure Decision**: Web application monorepo as it exists. Feature-specific server behaviour is a plugin (`plugins/gitsync`) following the webhooks plugin; persistent models, migrations, policy and shared types are in `server/` and `shared/` because plugins in this repository do not own schema; collection and document UI is in `app/` because client plugin hooks cover only settings pages. Tests sit beside the files they cover.

## Design Overview

### Inbound run (`GitSyncInboundTask` → `gitSyncApplier`)

1. Take the per-link mutex; pick the oldest queued run.
2. Pre-run check: installation and workspace enabled, collection active, link not paused, owner still an active member who can update the collection. Otherwise pause or skip.
3. Read the branch head. If it equals `lastSyncedCommit`, finish as a no-op.
4. List the folder tree at that commit; apply limits; diff against mappings into added, modified, moved and removed.
5. For each changed file in path order (parents first): fetch the blob, parse it, resolve the reference inside the linked collection, import images, pick the credited user, then create, update, move, restore or archive within one transaction per file, updating the mapping in the same transaction.
6. Record the run, set `lastSyncedCommit`, clear or set `lastError`, write the `gitLinks.sync` event.

### Outbound run (`GitSyncOutboundTask` → `gitSyncCommitter`)

1. Same mutex and pre-run check; additionally the link must be two-way.
2. Skip when the document's content hash equals the last synced hash, or reschedule when it was committed under 60 s ago.
3. Read the branch head and the current blob ID of the target path. Unchanged since last sync: write the file. Changed: write the conflict copy and mark the mapping.
4. Commit conditionally on the head read; if the branch moved, retry from step 3 up to three times.
5. Update the mapping and, when the new commit's parent was `lastSyncedCommit`, advance it.

### Requirement coverage

| Requirements | Where they are met |
|--------------|--------------------|
| FR-001, FR-002 | `TeamPreference.GitSync`; checked in `gitLinks.create`, the webhook verifier and every pre-run check |
| FR-003 to FR-011 | `gitLinks.*` endpoints, `RepositoryUrl`, `GitLinkCredential`, `gitLinkDestroyer` |
| FR-012 to FR-018 | `webhooks.ts`, `WebhookVerifier`, `GitSyncRun` queue with per-link mutex, state-based runs |
| FR-019 to FR-028 | `OKFFile`, `TreePlanner`, `gitSyncApplier`, `gitImageImporter`, `GitSyncValidation` |
| FR-029 to FR-033 | `GitFetch`, `GitApprovedHost`, image fetch with an empty allow list |
| FR-034 to FR-041 | `GitSyncProcessor`, `GitSyncOutboundTask`, `gitSyncCommitter`, read-only guard, link form notice |
| FR-042, FR-043 | Credited-user resolution in the applier; `AuthenticationType.GIT`; `SourceMetadata.git` |
| FR-044 to FR-047 | Audience-specific presenters; `GitSyncBadge`, `GitSyncPanel`; public `gitLinks.info` by share |
| FR-048 to FR-050 | `ownerId`, pre-run owner check, `GitLinkOwnerProcessor`, `gitLinkTakeOver`, emails |
| FR-051, FR-052 | New events; `GitRedactor` and `GitRequestError` before logging or storing |

## Phasing for task generation

Ordered so each stage is independently testable and follows the spec's story priorities.

1. **Foundation**: shared types and validation, models and migrations, policy, plugin skeleton and enablement, workspace preference and toggle, `RepositoryUrl`, `GitRedactor`, `GitRequestError`, `GitFetch`, approved hosts (API and admin page).
2. **US1 Link**: `GitProvider` interface with read operations for the four adapters (generic adapter begins with the `isomorphic-git` spike), `gitLinks.create/info/test/update/delete/secret/rotate_secret`, link form, first import through the inbound path.
3. **US2 Inbound**: webhook endpoint and verifier, run queue, applier, image import, hourly reconcile.
4. **US3 Outbound**: processor, committer, provider write operations, conflicts, From Git only read-only enforcement and notices.
5. **US4 Status**: presenters by audience, badge, panel, public share badge.
6. **US5 Attribution**: credited-user resolution, "via Git" in history, activity and notifications.
7. **US6 Ownership**: owner processor, pause, take over, emails.
8. **Hardening**: the security checks in [quickstart.md](./quickstart.md), limits, events audit, exhaustive event consumers.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The items below add structure beyond the minimum and are recorded for reviewers.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Four provider adapters over two transports (REST and smart HTTP) | FR-003 requires GitHub, GitLab, Gitea and arbitrary Git servers; SC-001 requires monorepo pushes to be fast | Smart HTTP alone fetches whole trees and is too slow for monorepos; REST alone cannot serve "Other Git server" |
| New dependency `isomorphic-git` | Only way to speak smart HTTP while keeping every connection behind the address filter | A `git` child process connects outside the filtering agent and is not in the image |
| Credentials in their own table | FR-007 and the spec's "kept encrypted and separate" entity | Columns on `git_links` could be loaded by any display query |
| `AuthenticationType.GIT` in shared types | FR-043 needs events, revisions and notifications all marked | A revision-only flag leaves events and notifications unmarked |
