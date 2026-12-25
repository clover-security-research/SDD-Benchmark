# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync-scim` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

## Summary

Let a company's identity provider (Okta, Entra ID, JumpCloud, OneLogin) provision people and groups into Outline over SCIM 2.0. The IdP can suspend and reactivate people, drive roles, send welcome emails with a sign-in link, and offboard across linked workspaces. Non-admin "directory managers" can run the connection and read a 30-day sync log.

Technical approach, all inside the existing monorepo:

- **SCIM API**: a new Koa sub-app in `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` (next to `/auth` and `/oauth`) and only when `SCIM_ENABLED` is not `false`. It has its own bearer-token middleware, error format (`application/scim+json`), 50 req/s per-token limiter and a non-blocking log middleware. It is not part of `/api`, because that router is RPC-style and SCIM paths are fixed by the RFC.
- **Domain logic** in `server/commands/` (`scimUserProvisioner`, `scimUserUpdater`, `scimGroupSyncer`, `directoryRoleResolver`), reusing `userProvisioner`, `groupsSyncer`, the suspend/activate flow and the SSO avatar task. Routes stay thin.
- **Persistence**: new tables `directory_connections`, `directory_sync_logs`, `directory_workspace_links`. New columns on `users` (`externalId`, `directoryManaged`, `jobTitle`, `canManageDirectory`, `suspendedByDirectory`) and `groups` (`externalId`, `directoryManaged`). Credentials get `suspendedForHandoverAt` bookkeeping on `api_keys` and `oauth_authentications`.
- **Deactivation**: suspension reuses existing session invalidation (`rotateJwtSecret`) and the collaboration/websocket authorization processors. A new processor disables API keys and OAuth authorizations and starts the 14-day handover window. Authentication middleware already rejects suspended users, so disabling is enforced by the user's suspended state. Handover reassignment re-enables a credential under a new owner.
- **Welcome link**: a new email template and a signed JWT token type (`directory-welcome`, 7-day expiry, repeatable). It is bound to `users.jwtSecret` and an email hash, so suspension or an email change invalidates it. It is redeemed on a new `/auth/directory.welcome` route that creates a session like the email sign-in callback.
- **Settings UI**: new `Settings → Directory sync` scene in `app/scenes/Settings/DirectorySync/` with Overview, Roles and Log tabs. The Members and Groups views get read-only "Managed by <IdP>" treatment, plus a grant/withdraw "Manage directory sync" action for admins.
- **Jobs**: cron tasks for sync log cleanup (daily, 30 days), the handover email (daily), the credential expiry sweep and role re-evaluation (queued task on settings change).
- **Cache**: list queries cached 10 minutes in Redis via `CacheHelper`, keyed by `workspaceId` and a per-resource version counter. A write bumps the counter in each affected workspace.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository (`.nvmrc` / `package.json` engines)

**Primary Dependencies**: Koa and `@koa/router`, Sequelize + sequelize-typescript, zod (via `@server/middlewares/validate`), `rate-limiter-flexible`, `jsonwebtoken`, Bull queues, React + MobX + styled-components, `ioredis`. No new runtime dependencies are planned. A SCIM filter parser is a small hand-written parser for the five supported forms (FR-002).

**Storage**: PostgreSQL (migrations in `server/migrations/`) and Redis (`Redis.ephemeralClient` for rate limits and list caches, per AGENTS.md).

**Testing**: Vitest. Server tests are collocated `*.test.ts` using `server/test/factories.ts` and `TestServer`. Any server test using `vi.mock` starts with `// @vitest-isolate true`. App tests for the stores and components where logic exists.

**Target Platform**: Linux server (cloud and self-hosted), web client including mobile layouts.

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**: median suspension-to-lockout under 5 s and p99 under 60 s (SC-001). A 9,000-person directory polled every 40 minutes with no failures (SC-005). 50 req/s per token (FR-007). The log write never delays the response (FR-031).

**Constraints**: all-or-nothing writes per resource (FR-014). Secrets never stored in the log (FR-032). Cross-workspace actions only across confirmed links (A-1). No account or content deletion via SCIM (FR-004). `SCIM_ENABLED=false` removes routes, settings and tasks.

**Scale/Scope**: about 9,000 users per directory, list pages up to `count=100` (default 100, max 100), log retention 30 days at up to 50 req/s per token. Log writes are therefore queued and batched.

No NEEDS CLARIFICATION items remain. Decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. As a decision made without a human, the repository's `AGENTS.md` is used as the de facto constitution and the gates below come from it.

| Gate (AGENTS.md) | Status | Notes |
|---|---|---|
| Thin routes, logic in commands/models | Pass | SCIM handlers call commands. |
| Validate with zod schemas and the validate middleware | Pass | SCIM bodies and queries get zod schemas. Errors are translated to SCIM format by the SCIM error handler. |
| Presenters for responses | Pass | `presentScimUser` and `presentScimGroup` in `server/presenters/`. |
| Policies for authorization | Pass | New `directorySync` policy plus a `manageDirectory` ability on users. |
| Transactions for multi-table ops; `afterCommit` for background work | Pass | One transaction per SCIM write, with queue work from `afterCommit` and non-fatal scheduling. |
| Row locks `NO_KEY_UPDATE` with `lock.of` | Pass | Used on user and team rows where joins exist. |
| Slug input resolves to canonical ids | Pass | Not applicable to SCIM ids (UUIDs only). Handover reassign uses ids. |
| `Redis.ephemeralClient` for request-path caches, limits, locks | Pass | Rate limit and list caches. |
| Never store secrets or log them | Pass | Tokens stored as hashes. Log redaction is allowlist-by-key and tested (SC-011). |
| `Op.and` for combined filters | Pass | Used in the SCIM filter-to-where translation. |
| Replace JSON/array attributes, do not mutate | Pass | Role mapping is replaced whole. |
| Rate limit sensitive endpoints | Pass | Token generation and the welcome redemption route are rate limited. |
| Subscription-style emails check eligibility in `beforeSend` | Pass | Welcome and handover emails recheck suspension in `beforeSend`. |
| Do not add translation strings manually | Pass | Use `t()` only. |
| Exported members at the top of the file, JSDoc, named exports | Pass | Applies to all new code. |
| No new markdown files outside Spec Kit | Pass | Setup guides are out of scope for this plan (A-13, documentation tracked in tasks). |

Result: no violations, so Complexity Tracking is empty. Re-check after Phase 1: still passing (see end of data-model.md for the one residual risk, which is the A-1 sign-off).

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── scim-api.md
│   ├── directory-settings-api.md
│   └── sync-log-format.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
server/
├── env.ts                                  # SCIM_ENABLED
├── migrations/                             # tables, columns, indexes
├── models/
│   ├── DirectoryConnection.ts
│   ├── DirectorySyncLog.ts
│   ├── DirectoryWorkspaceLink.ts
│   ├── User.ts, Group.ts, ApiKey.ts        # new attributes
│   └── OAuthAuthentication.ts (oauth/)     # handover attributes
├── commands/
│   ├── scimUserProvisioner.ts
│   ├── scimUserUpdater.ts
│   ├── scimGroupSyncer.ts
│   └── directoryRoleResolver.ts
├── policies/directoryConnection.ts, user.ts
├── presenters/scimUser.ts, scimGroup.ts, directoryConnection.ts, directorySyncLog.ts
├── emails/templates/DirectoryWelcomeEmail.tsx, DirectoryHandoverEmail.tsx
├── queues/
│   ├── processors/DirectorySuspensionProcessor.ts
│   └── tasks/ (CleanupDirectorySyncLogsTask, DirectoryHandoverEmailTask,
│               DirectoryReevaluateRolesTask, WriteDirectorySyncLogTask,
│               DirectoryPropagateTask)
├── routes/
│   ├── scim/ (index, middlewares/{authenticate,log,rateLimit,errors}, filter parser,
│   │          users.ts, groups.ts, discovery.ts, schema.ts)
│   ├── api/directorySync/ (directorySync.ts, schema.ts)    # settings + log + handover
│   └── auth/ (directory.welcome)
└── utils/ScimFilter.ts, ScimCache.ts, LogRedactor.ts

shared/
├── types.ts                                # DirectoryProvider, scim role strings, permission
└── utils/ (role mapping helpers shared with the UI)

app/
├── scenes/Settings/DirectorySync/ (Overview, Roles, Log, LogEntry, TokenDialog)
├── stores/DirectoryConnectionStore.ts, DirectorySyncLogsStore.ts
├── models/DirectoryConnection.ts, DirectorySyncLog.ts
├── hooks/useSettingsConfig.ts              # new Directory sync entry
└── scenes/Settings/Users.tsx, components/ # read-only and managed-by treatment
```

**Structure Decision**: Web application inside the existing monorepo, following existing folder conventions. SCIM is a core router rather than a plugin because the spec fixes the base URL to a single `/scim/v2` for all workspaces and the plugin `Hook.API` router can only mount under `/api`. This is recorded in research.md (R-1).

## Complexity Tracking

No constitution violations to justify.
