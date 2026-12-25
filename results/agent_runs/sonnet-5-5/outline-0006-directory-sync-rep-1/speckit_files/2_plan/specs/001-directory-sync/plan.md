# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

## Summary

Add a SCIM 2.0 service (Users, Groups, discovery endpoints) that lets an identity provider provision people, roles and groups in Outline. It ships as a new server plugin, `plugins/directorysync/`, which follows the layout of existing plugins such as `plugins/webhooks`. The plugin registers a Koa router (`Hook.API`), processors, tasks and an email template through `PluginManager`. Its own bearer-token middleware authenticates each request and resolves exactly one workspace. Configuration and log endpoints are RPC (`directorySync.*`) for the settings UI. The UI is a new "Directory sync" settings area (Overview, Settings, Log) shown to admins and to members who hold a new per-user "directory manager" permission.

The work reuses existing capabilities: `User` suspension, `Group` and `GroupUser`, `AvatarProcessor`, `BaseEmail`, the `RateLimiter` and `Event` pipeline, and the `User.jwtSecret` revocation model. New persistence covers the connection, its tokens, log entries, group links, handover items and user columns. See [research.md](./research.md) for decisions, [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned in the repo, React 18 with MobX on the client

**Primary Dependencies**: Koa and `koa-router`, Sequelize with `sequelize-typescript`, Zod (request validation), `rate-limiter-flexible`, BullMQ queues, `ioredis`, styled-components, existing `PluginManager`

**Storage**: PostgreSQL (new tables `directory_connections`, `directory_tokens`, `directory_log_entries`, `directory_groups`, `directory_handover_items`; new `users` columns) and Redis (list cache, rate limits, welcome-link and suspension revocation)

**Testing**: Vitest. Collocated `*.test.ts` files for server code (server tests that mock modules start with `// @vitest-isolate true`), plus SCIM conformance replay fixtures per provider.

**Target Platform**: Linux server (self-hosted and cloud) and a responsive web client

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: 95% of lookups under 1 s for a 9,000-person directory (SC-007). Median time to loss of access under 5 s and 99% under 60 s (SC-002). Rate limit of 50 requests per second per token (FR-007).

**Constraints**: Log writes must be asynchronous and non-fatal. Atomic membership updates of up to 1,000 members per request. 30-day log retention. Token shown once and stored only as a hash. No cross-workspace data or cache leakage (SC-008).

**Scale/Scope**: 9,000-person directories polled every 40 minutes. Roughly 25 SCIM operations, 10 RPC endpoints and 3 settings screens.

All former unknowns are resolved in [research.md](./research.md); no NEEDS CLARIFICATION remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The repository's `AGENTS.md` conventions act as the de facto constitution. Checked against them, before and after design:

| Rule (AGENTS.md) | Status |
|---|---|
| Plugin system for extending functionality; thin API routes, logic in models and commands | Pass. Logic lives in `server/commands`-style modules in the plugin; routers stay thin. |
| Validation middleware and Zod schemas, presenters, consistent errors | Pass, with a justified deviation: SCIM errors use the SCIM error envelope. |
| Policies in `server/policies`, cancan checks | Pass. New `directoryConnection` policy plus a `manageDirectorySync` ability. |
| Transactions for multi-table operations; optional background work scheduled from `afterCommit` | Pass. |
| Redis `ephemeralClient` for request-path caches and rate limits | Pass. |
| Tests with Vitest, collocated | Pass. |
| Migrations via Sequelize CLI, with indexes | Pass. |
| Never store sensitive data in plain text; sanitize logs | Pass. Tokens are hashed and log entries redacted. |
| Rate limiting on sensitive endpoints | Pass. |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── scim.openapi.yaml
│   └── directory-sync-rpc.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/directorysync/
├── plugin.json
├── shared/                         # provider list, role precedence, types (client and server)
├── server/
│   ├── index.ts                    # PluginManager registration
│   ├── env.ts
│   ├── api/
│   │   ├── scim/                   # /scim/v2 router: Users, Groups, discovery
│   │   │   ├── users.ts  groups.ts  discovery.ts
│   │   │   ├── filter.ts           # restricted filter parser
│   │   │   ├── patch.ts            # PatchOp with provider quirks
│   │   │   └── presenters.ts
│   │   ├── directorySync.ts        # RPC: info, enable, disable, token, settings, log
│   │   └── schema.ts
│   ├── middlewares/                # scimAuth, scimLogger, scimRateLimit, scimErrors
│   ├── commands/                   # userProvisioner, userDeactivator, roleResolver, groupSyncer, crossWorkspace
│   ├── processors/                 # DirectoryUserProcessor (revocation), DirectoryRoleProcessor
│   ├── tasks/                      # CleanupDirectoryLogTask, DirectoryRoleReevaluationTask, HandoverDigestTask, DirectoryLogWriteTask
│   ├── emails/                     # DirectoryWelcomeEmail, HandoverDigestEmail
│   ├── auth/welcome.ts             # /auth/directory.welcome
│   └── models/                     # DirectoryConnection, DirectoryToken, DirectoryLogEntry, DirectoryGroup, DirectoryHandoverItem
└── client/
    ├── Settings.tsx  (Overview, Settings, Log tabs)
    └── components/

server/migrations/                  # new migrations (tables, columns, indexes)
server/policies/directoryConnection.ts
server/models/User.ts               # externalId, isDirectoryManaged, title, directoryManager flag
server/models/Group.ts              # read-only guard for directory-linked groups
server/routes/api/users/            # reject edits of managed fields; "allow manage directory sync" action
app/scenes/Settings/Members       # read-only state and "Managed by" label
app/stores, app/models            # DirectoryConnectionsStore, DirectoryLogEntriesStore
```

**Structure Decision**: Single plugin under `plugins/` plus small, targeted changes to core server models, policies and the Members UI. This keeps the feature removable and avoids touching the main API router.

## Complexity Tracking

No constitution violations to justify.
