# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link one Outline collection to a folder of an HTTPS Git repository (GitHub, GitLab, Gitea, other Gitea-compatible) and sync it both ways in the Open Knowledge Format. A new `plugins/git-sync` plugin provides provider adapters, an unauthenticated webhook, background tasks and the settings UI. New core models (`GitLink`, `GitSyncRun`, `GitFileMapping`) hold state, with encrypted write-only secrets. Inbound pushes are verified by the link's stored provider, ordered per link with a mutex and a unique per-commit run row, and applied through the existing document commands so editors see changes live. Outbound edits are debounced for 60 seconds and committed through provider contents APIs with optimistic concurrency, producing `.outline-conflict.md` copies on conflict. Network access reuses `server/utils/fetch.ts` and the operator's `ALLOWED_PRIVATE_IP_ADDRESSES`. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository

**Primary Dependencies**: Koa and the plugin router, Sequelize, BullMQ-based queues and `MutexLock`, Y.js and the collaboration server, `js-yaml` (already used by `OKFHelper`), `node-fetch` via `server/utils/fetch.ts`, React, MobX and styled-components for the client. No new dependencies are planned.

**Storage**: PostgreSQL (three new tables, two new nullable columns, see [data-model.md](./data-model.md)); Redis for locks, rate limits and queues.

**Testing**: Vitest (`yarn test <path>`), server tests with a `// @vitest-isolate true` header where `vi.mock` is used; provider HTTP mocked at the `fetch` boundary.

**Target Platform**: Self-hosted and cloud Linux server plus the responsive web client.

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**: Push visible in Outline within 15 s (p50) and 60 s (p95); outbound commit within 90 s of last edit (p95); first import of 500 documents under 5 minutes (bounded concurrency of 4 provider requests per run).

**Constraints**: No server-side git clone; every outbound request passes the private-address filter; secrets never serialized, logged or stored in run history; provider rate limits honoured with back-off.

**Scale/Scope**: One link per collection, one folder per link, files up to 1 MB, pushes of thousands of files processed in paced chunks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template with no ratified principles, so it imposes no gates. The binding rules are those in `AGENTS.md`; the design is checked against them:

| Rule | Status |
|------|--------|
| Plugins and layered structure (models, policies, presenters, thin routes, commands) | Pass: routes call model methods and tasks. |
| Policies for authorization, `AuthenticationType.APP` for credential-changing routes | Pass: all link actions go through `authorize(user, "manage", collection)`; no account credentials are touched. |
| Transactions, `afterCommit` for optional queue work, row locks for content replacement | Pass: see R6, R9. |
| Webhook secrets: constant-time compare, rate limit, body limit | Pass: R5. |
| Untrusted bodies bounded while reading | Pass: provider responses and webhook bodies are size-capped during streaming. |
| `sanitizeUrl` / no secrets in logs | Pass: R15 redaction utility; no `toDOM` changes. |
| Redis `ephemeralClient` for locks and rate limits | Pass: `MutexLock` and `RateLimiter` are used. |
| Test hygiene (collocated tests, isolation header) | Planned in structure below. |

**Post-design re-check (after Phase 1)**: No violations. No Complexity Tracking entries required.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── webhook.md
│   └── okf-file.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/git-sync/
├── plugin.json
├── shared/
│   └── types.ts                      # provider, direction, state enums, summary types
├── server/
│   ├── index.ts                      # PluginManager registrations (API, tasks, processors)
│   ├── env.ts                        # GIT_SYNC_BETA_TEAM_IDS
│   ├── api/
│   │   ├── gitSync.ts                # info, create, update, test, takeover, rotateSecret, delete, runs
│   │   ├── webhook.ts                # POST gitSync.webhook/:linkId
│   │   └── schema.ts
│   ├── providers/
│   │   ├── GitProvider.ts            # interface
│   │   ├── GitHubProvider.ts
│   │   ├── GitLabProvider.ts
│   │   └── GiteaProvider.ts          # also serves "other"
│   ├── lib/
│   │   ├── GitWebhookVerifier.ts
│   │   ├── redact.ts                 # redactGitSecrets
│   │   ├── paths.ts                  # folder/path normalization and escape checks
│   │   └── attribution.ts            # commit author to member / via Git
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts     # ordered drain per link, reconcile
│   │   ├── GitSyncOutboundTask.ts    # debounced commit, move, delete, conflict copy
│   │   └── CleanupGitSyncRunsTask.ts
│   ├── processors/
│   │   ├── GitSyncOutboundProcessor.ts   # documents.* events, debounce, echo suppression
│   │   └── GitSyncOwnerProcessor.ts      # suspend/delete/demote pauses links
│   └── **/*.test.ts
└── client/
    ├── index.tsx                     # collection menu entry
    └── components/
        ├── GitSyncBadge.tsx
        ├── GitSyncPanel.tsx
        ├── GitSyncSettingsDialog.tsx
        └── GitConflictNotice.tsx

server/
├── models/GitLink.ts, GitSyncRun.ts, GitFileMapping.ts (+ tests)
├── models/helpers/OKFHelper.ts       # add front matter parser
├── migrations/<ts>-create-git-sync.js, <ts>-add-revision-via-git.js
├── policies/document.ts, collection.ts, gitLink.ts
├── presenters/collection.ts, document.ts, gitLink.ts, gitSyncRun.ts
└── types.ts                          # new events

shared/types/team.ts                  # TeamPreference.GitSync
shared/types/integrations.ts          # no change (dedicated model)

app/
├── models/GitLink.ts, GitSyncRun.ts
├── stores/GitLinksStore.ts
└── scenes/Collection/components/     # badge placement, read-only banner
```

**Structure Decision**: Web application inside the existing monorepo. The feature is a plugin for provider, API and UI code, with models, policies, presenters, migrations and events in core because they integrate with the document and permission pipeline.

## Phasing

1. **Foundation**: migrations, models, policies, TeamPreference, release flag, redaction and path utilities.
2. **Inbound (P1)**: provider adapters (read), link API and test connection, first import, webhook and verification, ordered drain, `resource` handling, image handling.
3. **Outbound (P2)**: debounce processor, provider writes, move/delete, conflict copies, echo suppression, read-only inbound links.
4. **Status and authorship (P2)**: presenters, badge, panel, share visibility, attribution, live updates.
5. **Ownership and hardening (P3)**: owner pause processors, take over, unlink, metrics, cleanup task, private-network tests.

## Complexity Tracking

No constitution violations to justify.
