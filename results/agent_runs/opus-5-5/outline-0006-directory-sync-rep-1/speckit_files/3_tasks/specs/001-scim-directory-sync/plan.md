# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scim-directory-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a SCIM 2.0 service at `/scim/v2` so a workspace's identity provider can provision, update, suspend and reactivate people, push groups and drive roles, with every action confined to the workspace that owns the bearer token. The service is a core Koa router mounted beside `/api` and `/mcp`. It authenticates with hashed `ol_scim_` tokens stored on a new per-workspace `directory_connections` row, rate-limits per token in Redis, and runs each write in one PostgreSQL transaction (advisory lock per email for idempotent create/link). It reuses existing Outline mechanisms: suspension (`users.suspend` event → session, collaboration, API key and OAuth cut-off), the last-admin guard, `UploadUserAvatarTask`, the email system, and the 1.13 `external_groups` link (extended to directory connections). A redacted, fire-and-forget `directory_sync_logs` table backs the troubleshooting log (30-day retention). The settings UI adds a **Directory sync** scene usable by admins and by members granted a new per-user directory manager permission, and admin-only safeguards cover Admin role management. Decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict, `typescript ^7`) on Node.js 22/24/26 (per `package.json` engines). React 19 for the client.

**Primary Dependencies**: Koa 3 + `koa-router` + `koa-mount` (server), Sequelize 6 + `sequelize-typescript` (ORM), Zod 4 (`validate()` schemas), `rate-limiter-flexible` + ioredis (`Redis.ephemeralClient`), Bull-backed `BaseTask`/`CronTask`/`BaseProcessor` queues, existing email templates (`BaseEmail`), MobX 6 + styled-components (client). No new runtime dependency.

**Storage**: PostgreSQL. New tables `directory_connections` and `directory_sync_logs`. New columns on `users`, `groups` and `external_groups`. New concurrent index `users ("teamId", lower(email))`. Redis is used only for rate limiting and the `lastRequestAt` debounce. There is no list cache (research R5).

**Testing**: Vitest (`yarn test <file>`), collocated `*.test.ts` server specs that use the existing test DB, `server/test/factories.ts`, and supertest-style `getTestServer()`. Any spec using `vi.mock` starts with `// @vitest-isolate true`.

**Target Platform**: Linux server (self-hosted and cloud), modern browsers for the settings UI.

**Project Type**: Web service + web application (monorepo: `server/`, `app/`, `shared/`).

**Performance Goals**: About 4 SCIM req/s sustained, bursts of 25, per workspace with 9,000 people; p99 < 1 s (SC-003). Deactivation → loss of access median < 5 s, p99 < 60 s (SC-001). Role reconcile for all managed users < 60 s (FR-021).

**Constraints**: 50 req/s per token (FR-006). Writes are atomic per resource, and group membership changes of up to 1,000 members apply as a whole (FR-007). Logging must not delay responses (FR-036). No secrets are stored or logged (FR-037, SC-007). No cross-workspace reads or writes (FR-003, SC-008). Body limit 1 MB.

**Scale/Scope**: Up to about 10k users and a few hundred groups per workspace. About 30 days × 350k requests/day of log rows at peak per large workspace. Partitioned daily cleanup, indexes on `(directoryConnectionId, createdAt)` and a GIN index on `subjects`. 4 IdPs must pass their validators (SC-002).

All items resolved in Phase 0. No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it has no ratified principles. As the spec records, the repository's `AGENTS.md` rules serve as the governing gates:

| Gate (from AGENTS.md) | Pre-design | Post-design | How the design complies |
|---|---|---|---|
| Strict TypeScript, no `any`, interfaces over types, JSDoc on exports, named exports for new classes | PASS | PASS | Planned modules are typed. SCIM payloads are typed via Zod inference, and no `any` is needed for passthrough (`Record<string, unknown>` only at the parse boundary). |
| Thin routes; business logic in models/commands | PASS | PASS | `server/routes/scim/*` delegate to `server/commands/scim*` commands and `DirectoryConnection` model methods. |
| Validation middleware and schemas | PASS | PASS | Zod schemas in `server/routes/scim/schema.ts` and the API `schema.ts` files. A SCIM-specific error mapper wraps `validate()` failures. |
| Transactions for multi-table ops; `LOCK.NO_KEY_UPDATE` with `lock.of`; `afterCommit` + non-fatal scheduling | PASS | PASS | Research R8. Every side effect uses `afterCommit` + `scheduleOptional`. |
| `Op.and` when filters constrain the same field; replace JSON instead of mutating it | PASS | PASS | Filter builder composes with `Op.and`. `roleMapping` is replaced as a whole. |
| Indexes for query performance; concurrent index creation on large tables | PASS | PASS | data-model §1–5. |
| Authorization via `server/policies` (cancan) before data access | PASS | PASS | `manageDirectory` / `administerDirectory` abilities. Group policies deny edits to directory groups. |
| Case-insensitive exact email match within the workspace | PASS | PASS | `lower(email)` = `lower(:email)` AND `teamId`. |
| Account email/credential management routes use `AuthenticationType.APP` | PASS | PASS | Token generation/revocation and manager grants require APP sessions. |
| Rate limiting via `Redis.ephemeralClient` | PASS | PASS | Research R4. |
| Never store sensitive data in plain text; log sanitization by normalized key names | PASS | PASS | Tokens are hashed. The redactor matches normalized names (research R9). |
| Bulk deletions load models and delete each with context so processors get per-item events | PASS | PASS | Group DELETE destroys with context. Membership removals use `GroupUser` destroy with context per item, or emit per-item `groups.remove_user` events. |
| Do not use `useLocation` in persistent components; stable props; `observable.map` for keyed membership | PASS | PASS | The settings scene is a routed page. Log rows use stable props. |
| Do not create new markdown files (outside Spec Kit docs); do not add translation strings manually | PASS | PASS | Only Spec Kit documents are created. Strings use `t()` and are extracted automatically. |
| Tests collocated, no new test directories; `@vitest-isolate` when mocking | PASS | PASS | quickstart §1 lists collocated files only. |

**Result**: All gates pass. There are no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-scim-directory-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── scim-api.md      # External SCIM 2.0 contract (/scim/v2)
│   ├── internal-api.md  # RPC endpoints for settings, log, manager permission, welcome route
│   └── ui.md            # Settings, members, groups, login and email UI contract
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/plans.ts                         # + PlanFeature.DirectorySync
├── types/user.ts | types/index.ts         # + DirectoryIdp enum, SuspensionSource enum
└── validations.ts                         # + DirectorySyncValidation (mapping limits)

server/
├── env.ts                                 # + DIRECTORY_SYNC_ENABLED (default true)
├── services/web.ts                        # mount("/scim/v2", scim) before CSRF/CSP
├── migrations/
│   ├── <ts>-create-directory-connections.js
│   ├── <ts>-add-directory-columns-to-users.js
│   ├── <ts>-add-users-team-id-lower-email-index.js      # CONCURRENTLY
│   ├── <ts>-add-directory-columns-to-groups-and-external-groups.js
│   └── <ts>-create-directory-sync-logs.js
├── models/
│   ├── DirectoryConnection.ts (+ .test.ts)
│   ├── DirectorySyncLog.ts
│   ├── User.ts | Group.ts | ExternalGroup.ts            # new columns, getters
│   └── index.ts
├── policies/
│   ├── directoryConnection.ts             # manageDirectory, administerDirectory
│   ├── group.ts | user.ts                 # deny edits to directory-managed groups/fields
│   └── index.ts
├── presenters/
│   ├── directoryConnection.ts | directorySyncLog.ts
│   ├── scim/user.ts | scim/group.ts | scim/listResponse.ts | scim/discovery.ts
│   └── user.ts                            # title, directoryManaged, directoryIdp
├── routes/scim/
│   ├── index.ts                           # router: logger → auth → rate limit → body → routes; SCIM error handler
│   ├── middlewares/{scimAuthentication,scimRateLimiter,scimRequestLogger,scimErrorHandler}.ts
│   ├── users.ts | groups.ts | discovery.ts
│   ├── schema.ts                          # Zod + IdP normalization
│   └── *.test.ts                          # users, groups, auth, log
├── routes/api/
│   ├── directoryConnections/{index,directoryConnections,schema}.ts (+ test)
│   ├── directorySyncLogs/{index,directorySyncLogs,schema}.ts (+ test)
│   ├── users/users.ts                     # + users.updateDirectoryManager; managed-field guards
│   └── index.ts                           # register routers
├── routes/auth/                           # + directory.welcome redirect route (+ test)
├── commands/
│   ├── scimUserProvisioner.ts (+ test)    # create/link/replace/patch/deactivate
│   └── scimGroupProvisioner.ts (+ test)   # create/replace/patch/delete, membership
├── utils/
│   ├── scim/{filter,redact,errors,patch}.ts (+ tests)
│   └── directorySync.ts (+ test)          # entitlement, DirectoryRoleHelper
├── queues/tasks/
│   ├── DirectoryRoleReconcileTask.ts (+ test)
│   ├── DirectoryAccessRevokedNotificationTask.ts
│   └── CleanupDirectorySyncLogsTask.ts (+ test)
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx
│   ├── DirectoryEmailChangedEmail.tsx
│   └── DirectoryAccessRevokedEmail.tsx
├── commands/groupsSyncer.ts               # ignore directory-linked external groups
└── types.ts                               # new event names

app/
├── models/DirectoryConnection.ts
├── stores/DirectoryConnectionsStore.ts | stores/RootStore.ts
├── models/User.ts | models/Group.ts       # directoryManaged, directoryIdp, title, isDirectoryManaged
├── hooks/useSettingsConfig.ts             # Directory sync entry
├── scenes/Settings/DirectorySync.tsx
├── scenes/Settings/components/DirectorySync/{Overview,Setup,Roles,Log,LogEntryDrawer,TokenDialog}.tsx
├── scenes/Settings/Authentication.tsx     # admin toggle
├── scenes/Settings/components/UsersTable.tsx | GroupsTable.tsx  # badges, read-only controls
├── menus/UserMenu.tsx (or actions/definitions/users.tsx)        # Allow managing directory sync
└── scenes/Login/                          # email prefill, welcome-expired notice
```

**Structure Decision**: This is a web application in the existing monorepo. The SCIM service is core server code (`server/routes/scim`), not a plugin, because it needs its own top-level mount and new core model columns (research R1). Settings live in the existing `app/scenes/Settings` structure. Shared enums go in `shared/types`.

### Implementation phases (input for /speckit-tasks)

1. **Foundation**: env flag, `PlanFeature`, migrations, models, policies, entitlement helper, SCIM router skeleton with auth, rate limit, error format, request logger and redaction, discovery endpoints. (Blocks everything.)
2. **US1 + US2 (P1)**: `scimUserProvisioner` (create/link, filters, PUT/PATCH/DELETE, suspend/reactivate with source tracking, `jwtSecret` rotation), welcome email + `directory.welcome` route, avatar task hook, access-revoked admin notice, managed-field guards in `users.*`.
3. **US3 (P2)**: `scimGroupProvisioner`, `external_groups`/`groups` extensions, role resolution (inline + `DirectoryRoleReconcileTask`), admin protection, last-admin mapping, group policies, `groupsSyncer` exclusion.
4. **US4 (P2)**: `directoryConnections.*` API, `users.updateDirectoryManager`, settings scene (Overview, Setup, Roles), Authentication toggle, Members badge and actions.
5. **US5 (P3)**: `directorySyncLogs.list/info/export`, Log tab and drawer, cleanup cron.
6. **US6 (P3)**: profile/title mapping, email change with 409 and both notifications, profile title display.
7. **Polish**: metrics/structured logs, cross-workspace test sweep, IdP validator dry runs, `yarn tsc`/`yarn lint`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The section is intentionally empty.
