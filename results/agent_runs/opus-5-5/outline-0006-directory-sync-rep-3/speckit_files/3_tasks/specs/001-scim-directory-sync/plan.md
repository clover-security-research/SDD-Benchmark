# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scim-directory-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a workspace's identity provider (Okta, Entra ID, JumpCloud, OneLogin) manage people, groups and roles in Outline through SCIM 2.0.

The SCIM endpoint is a new bearer-token Koa app mounted at `/scim/v2`, outside the RPC `/api` stack and before CSRF middleware, like `/mcp`. A per-workspace `DirectoryConnection` holds a hashed token (with a one-hour grace period for the previous token), the IdP choice, the default role, IdP-group-to-role mappings and an admin-only "Directory may assign the Admin role" guard.

SCIM writes run as commands in a single transaction and reuse the existing pipelines:
- `users.suspend` handles session, websocket, collaboration and OAuth revocation, plus `jwtSecret` rotation.
- `ExternalGroup` handles group links, and the read-only UI already exists.
- `User.checkRoleChange` provides last-admin protection.
- `UploadUserAvatarTask` imports photos.
- `BaseEmail` sends email.

New pieces:
- A stateless 7-day `directory-welcome` JWT for first sign-in.
- A redacted, searchable, 30-day sync log written after each response.
- A per-workspace versioned Redis list cache.
- A 50 req/s per-token limiter.
- A per-person "directory manager" permission.
- Admin-confirmed workspace links that propagate suspension and profile changes.
- A **Settings → Directory sync** scene, with Overview, Token, Roles and Log tabs.

See [research.md](./research.md) for every decision.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22/24/26 (`package.json` engines). React 19 for the web client.

**Primary Dependencies**:
- Server: Koa 3, `@koa/router`, `koa-mount`, `koa-body`; Sequelize 6 with `sequelize-typescript`; zod 4 validation; Bull task queues; ioredis; `rate-limiter-flexible`; JWT utilities in `server/utils/jwt.ts`.
- Client: MobX 6, styled-components 6.
- No new runtime dependency. The SCIM filter and PATCH handling are hand-written ([research R4](./research.md#r4-scim-protocol-implementation-parsing-filters-patch-errors)).

**Storage**:
- PostgreSQL:
  - New tables `directory_connections`, `directory_role_mappings`, `directory_sync_logs` and `team_links`.
  - New columns on `users`.
  - `external_groups` extended.
- Redis (`Redis.ephemeralClient`): list cache, rate limits and throttles.

**Testing**: Vitest (`yarn test <file>`), with collocated `*.test.ts` files. Server tests use real Postgres and Redis through the existing harness and factories. Recorded IdP request fixtures are replayed.

**Target Platform**: Linux server (cloud and self-hosted) and evergreen browsers. The responsive web client also covers mobile.

**Project Type**: Web application. A monorepo with a Koa API server (`server/`), a React client (`app/`), shared code (`shared/`) and plugins (`plugins/`).

**Performance Goals**:
- 9,000-person directory polled every 40 minutes, which is about 3.75 req/s sustained with 25 req/s bursts, with no failed cycles (SC-003).
- Deprovisioning median under 5 s, p99 under 60 s (SC-001).
- Role re-evaluation for 10,000 people within 1 minute (SC-009).
- Sync log visible within 1 s of a request.

**Constraints**:
- Rate limit of 50 req/s per token, answered with SCIM 429.
- Atomic writes, with the response showing the final state.
- Strict workspace scoping (SC-008).
- No token or password in clear text anywhere in logs or storage.
- Logging must not add latency.
- Read-by-id never cached.
- Up to 1,000 members per group request.

**Scale/Scope**:
- About 42 functional requirements and 7 user stories.
- Roughly 4 new models and 4 migrations, about 12 SCIM routes and 12 RPC routes, 5 new tasks and processors, 4 email templates, and 1 new settings scene with 4 tabs plus changes to Authentication, Members, Groups and Profile.
- Log volume up to about 330k rows per large workspace per day.

All Technical Context unknowns are resolved in [research.md](./research.md). None remain marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It has no ratified principles. The binding project rules are therefore those in `AGENTS.md`, and the gates below are derived from them.

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Use existing stack and structure (models in `server/models`, policies in `server/policies`, commands for multi-model logic, presenters, zod validation, MobX stores in `app/stores`) | PASS | PASS | All new code sits in those folders. The SCIM app follows the `/mcp` precedent. |
| G2 | Strict TypeScript, no `any`, avoid `unknown` and assertions; JSDoc on exported functions | PASS | PASS | SCIM payloads are parsed with zod into typed interfaces. Log bodies are typed as `JSONValue` (existing shared type) rather than `unknown` where possible. |
| G3 | Transactions for multi-table work; optional background work from `afterCommit` with non-fatal scheduling | PASS | PASS | One transaction per SCIM write ([R5](./research.md#r5-atomic-writes-and-response-shows-final-state-fr-012)). Emails, avatar, cache bumps and propagation run afterCommit. |
| G4 | Bulk deletions that drive authorization or websockets delete per item with context | PASS | PASS | Group membership removal and group deletion use `destroyWithCtx` per row ([R8](./research.md#r8-groups-reusing-externalgroup)). |
| G5 | Policies verify permissions before data access; cancan abilities | PASS | PASS | New abilities `manageDirectorySync`, `configureDirectorySync`, `grantDirectoryManager` and `revokeDirectoryManager`, and extended user and group rules ([contracts/rpc-api.md](./contracts/rpc-api.md)). |
| G6 | Exact case-insensitive email matching within the workspace when linking accounts | PASS | PASS | `lower(email)` equality scoped to `teamId` ([R7](./research.md#r7-email-uniqueness-and-case-insensitive-matching)). |
| G7 | Rate limiting on sensitive endpoints; `Redis.ephemeralClient` for caches, limits and locks | PASS | PASS | A per-token SCIM limiter, plus limits on `rotateToken`, `logs.export`, `teamLinks.create` and the welcome route. Cache and throttles use the ephemeral client ([R3](./research.md#r3-rate-limiting-50-reqs-per-token-and-the-global-limiter), [R14](./research.md#r14-list-response-cache-fr-042-sc-003)). |
| G8 | Never store secrets in plain text; sanitize logs; no sensitive data in errors | PASS | PASS | Only token hashes are stored. A dedicated redactor handles headers, `password` and the raw token ([R15](./research.md#r15-sync-log-storage-redaction-and-retention-fr-036fr-039)). SCIM 500s carry no internals. |
| G9 | Subscription-style emails reload the recipient in `beforeSend` | PASS | PASS | All four templates reload the recipient and skip suspended or deleted people ([contracts/welcome-link-and-emails.md](./contracts/welcome-link-and-emails.md)). |
| G10 | Updating Sequelize JSON/array attributes replaces the value; tests reload models | PASS | PASS | `searchTerms` is written once. Mapping saves replace the whole set. Tests reload. |
| G11 | Migrations via Sequelize CLI; appropriate indexes | PASS | PASS | Four migrations with the indexes listed in [data-model.md](./data-model.md). |
| G12 | React: functional components, `handle*` handlers, stable props, `useLocationSelector` in persistent components, a11y, styled-components; `CoalescedFetch` for store dedupe | PASS | PASS | [contracts/ui.md](./contracts/ui.md). The new scene is not a persistent layout component. Stores use `CoalescedFetch`. |
| G13 | Do not create new markdown files (repo rule) | N/A | N/A | Spec Kit documents are exempt by user instruction. No other markdown is created. |
| G14 | Tests collocated; no new test directories; `// @vitest-isolate true` when mocking modules | PASS | PASS | [R22](./research.md#r22-testing-strategy), and the test paths listed in [quickstart.md](./quickstart.md). |
| G15 | UI strings in US English and full sentences; translations auto-extracted | PASS | PASS | [contracts/ui.md](./contracts/ui.md). |

**Result**: every gate passes and nothing goes in Complexity Tracking. The constitution file should be ratified with `/speckit-constitution` separately. That is outside this step.

## Project Structure

### Documentation (this feature)

```text
specs/001-scim-directory-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── scim-api.md
│   ├── rpc-api.md
│   ├── welcome-link-and-emails.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+` and changed files `~`.

```text
shared/
├── types/auth.ts                         ~ AuthenticationType.SCIM
├── types/plans.ts                        ~ PlanFeature.DirectorySync
├── types/directorySync.ts                + DirectoryProvider, DirectorySyncLogResource enums
├── utils/PlanHelper.ts                   ~ DirectorySync on Business/Enterprise
└── utils/DirectoryRoleHelper.ts (+test)  + pure role resolution (explicit → highest mapped → default)

server/
├── env.ts                                ~ DIRECTORY_SYNC_ENABLED (public), DIRECTORY_SYNC_GA
├── types.ts                              ~ BaseEvent.actorId: string | null; new event names
├── services/web.ts                       ~ mount("/scim/v2", scim) before CSRF/CSP
├── middlewares/rateLimiter.ts            ~ defaultRateLimiter skips /scim/v2
├── migrations/
│   ├── <ts>-create-directory-connections.js        + (+ directory_role_mappings)
│   ├── <ts>-add-directory-fields-to-users.js       + externalId, title, directoryConnectionId,
│   │                                                  suspendedByDirectoryConnectionId, isDirectoryManager, indexes
│   ├── <ts>-add-directory-connection-to-external-groups.js  +
│   ├── <ts>-create-directory-sync-logs.js          +
│   └── <ts>-create-team-links.js                   +
├── models/
│   ├── DirectoryConnection.ts (+test)    +
│   ├── DirectoryRoleMapping.ts           +
│   ├── DirectorySyncLog.ts (+test)       +
│   ├── TeamLink.ts (+test)               +
│   ├── User.ts                           ~ new columns, isDirectoryManaged, getDirectoryWelcomeToken, cache-version hooks
│   ├── ExternalGroup.ts                  ~ directoryConnectionId, nullable provider
│   ├── Group.ts, GroupUser.ts, TeamDomain.ts  ~ cache-version afterCommit hooks
│   ├── Team.ts                           ~ TeamFlag.DirectorySyncPreview
│   └── index.ts                          ~ register models
├── commands/directory/
│   ├── directoryUserProvisioner.ts (+test)   + create or link by email, welcome email
│   ├── directoryUserUpdater.ts (+test)       + replace/patch profile, email change, admin guard
│   ├── directoryUserSuspender.ts (+test)     + suspend, rotate jwtSecret, integrations notice
│   ├── directoryUserActivator.ts (+test)     + unsuspend, welcome email
│   ├── directoryRoleApplier.ts (+test)       + role resolution + admin/last-admin guards
│   └── directoryGroupSyncer.ts (+test)       + create/replace/patch/delete groups, atomic membership
├── utils/scim/
│   ├── ScimFilter.ts (+test)             + strict filter parser
│   ├── ScimPatch.ts (+test)              + PatchOp applier (path-less, value filters, URNs)
│   ├── ScimCoerce.ts (+test)             + string booleans, primary email, drop password
│   ├── ScimError.ts                      + SCIM error responses
│   ├── ScimSchemas.ts                    + ServiceProviderConfig / ResourceTypes / Schemas
│   ├── ScimListCache.ts (+test)          + versioned per-team Redis cache
│   └── ScimLogRedactor.ts (+test)        + header/password/token redaction, searchTerms extraction
├── utils/DirectorySyncHelper.ts (+test)  + isAvailable(team), baseUrl
├── utils/jwt.ts                          ~ directory-welcome token verify
├── utils/authentication.ts               ~ signIn option recordSignIn: false
├── presenters/scim/{user,group}.ts       + SCIM resource presenters
├── presenters/directoryConnection.ts     + RPC presenters
├── presenters/directorySyncLog.ts        +
├── presenters/teamLink.ts                +
├── presenters/user.ts, group.ts, index.ts ~ title, managedBy, suspendedBy, isDirectoryManager, directory source
├── policies/directorySync.ts             + manage/configure abilities
├── policies/user.ts, group.ts, index.ts  ~ managed-user/group restrictions, grant/revoke manager
├── routes/scim/
│   ├── index.ts (+test)                  + Koa app: tracer, body parser (scim+json), log capture,
│   │                                        error handler, auth, rate limiter, routers
│   ├── middlewares/scimAuthentication.ts +
│   ├── middlewares/scimLogger.ts         +
│   ├── middlewares/scimErrorHandler.ts   +
│   ├── users.ts (+test)                  +
│   ├── groups.ts (+test)                 +
│   ├── discovery.ts (+test)              +
│   ├── idpFixtures.test.ts               + Okta/Entra/JumpCloud/OneLogin replay
│   └── schema.ts                         +
├── routes/api/directorySync/{directorySync.ts,schema.ts,directorySync.test.ts}  +
├── routes/api/teamLinks/{teamLinks.ts,schema.ts,teamLinks.test.ts}               +
├── routes/api/users/users.ts             ~ update_directory_manager; reject name/email edits of managed users
├── routes/api/groups/groups.ts           ~ block edits of directory groups
├── routes/api/index.ts                   ~ register new routers
├── routes/auth/directoryWelcome.ts (+test) + GET /auth/directory.welcome
├── routes/auth/index.ts                  ~ register welcome route
├── commands/groupsSyncer.ts, queues/tasks/SyncUserGroupsTask.ts  ~ ignore directory ExternalGroups
├── queues/tasks/
│   ├── DirectoryRoleEvaluationTask.ts (+test)       +
│   ├── PropagateDirectoryUserChangeTask.ts (+test)  +
│   └── CleanupDirectorySyncLogsTask.ts (+test)      + hourly cron, 30-day retention
├── queues/processors/*                   ~ null-actor handling where events are consumed
└── emails/templates/
    ├── DirectoryWelcomeEmail.tsx             +
    ├── DirectoryEmailChangedEmail.tsx        +
    ├── DirectoryIntegrationsAffectedEmail.tsx +
    └── index.ts                              ~

app/
├── models/DirectoryConnection.ts         +
├── stores/DirectoryConnectionsStore.ts   + (CoalescedFetch) ; stores/index.ts ~
├── models/User.ts, Group.ts              ~ title, managedBy, suspendedBy, isDirectoryManager, directory source
├── hooks/useSettingsConfig.ts            ~ Directory sync item (can.manageDirectorySync)
├── routes/settings.tsx                   ~ tab sub-routes
├── scenes/Settings/DirectorySync/
│   ├── index.tsx                         + header + Tabs
│   ├── Overview.tsx                      + IdP picker, stats, linked workspaces
│   ├── Token.tsx                         + generate/rotate, show-once, CopyButton
│   ├── Roles.tsx                         + default role, mapping table, admin-role switch
│   ├── Log.tsx                           + filters, table, download
│   └── components/{LogEntry,LinkedWorkspaces,RoleMappingRow,ProviderHelp}.tsx +
├── scenes/Settings/Authentication.tsx    ~ Directory sync switch + confirm-on-disable
├── scenes/Settings/components/UsersTable.tsx ~ Managed by / Suspended by badges
├── actions/definitions/users.tsx         ~ toggleDirectoryManager action
├── hooks/useUserMenuActions.ts           ~ add action
├── scenes/Settings/components/GroupsTable.tsx, GroupDialogs.tsx ~ directory source label
├── components/UserProfile*               ~ show title
└── scenes/Login/*                        ~ welcome-link-expired notice
```

**Structure Decision**: this is the existing web-application monorepo layout. Server work is core code in `server/` (models, commands, policies, routes, tasks, emails), and client work is core code in `app/`, because the feature changes core models, policies and auth paths. Plugins cannot mount top-level routes ([R1](./research.md#r1-where-the-scim-endpoint-lives-and-how-it-is-mounted)). Shared enums and the pure role resolver go in `shared/`. No new top-level directories or test directories are created.

## Implementation Phasing (guidance for `/speckit-tasks`)

The phases follow the spec's priorities. Each phase can be tested independently.

1. **Foundation**:
   - Migrations, models, env and plan gating.
   - `AuthenticationType.SCIM` and the null-actor event type.
   - Policies.
   - The SCIM app skeleton: auth, error handler, rate limiter, log capture, discovery.
   - `directorySync.info/update/rotateToken`, plus the Authentication toggle and Token tab.
2. **P1, US2 Provision** and **P1, US1 Deprovision**:
   - Users endpoints with filters, PATCH and coercion, and Groups endpoints.
   - The provisioner, updater, suspender, activator and group syncer.
   - The list cache.
   - Managed badges and read-only enforcement.
3. **P2, US3 Welcome**: the welcome JWT and route, and the email templates.
4. **P2, US4 Roles**: the role resolver and applier, the mappings RPC and Roles tab, and the evaluation task.
5. **P2, US5 Directory managers**: the grant/revoke action, the ability-driven settings visibility, and audit events.
6. **P3, US6 Log**: the log RPC, filters, download, Log tab, and cleanup task.
7. **P3, US7 Linked workspaces**: `TeamLink`, the `teamLinks.*` RPC, the propagation task, and the Overview UI.
8. **Hardening**: IdP fixture replay, metrics, load check against the SC-003 profile, and the IdP validators (SC-002).

## Key Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Widening `BaseEvent.actorId` to nullable breaks processors that dereference the actor | `tsc` surfaces every site. Each is fixed to handle `null`. Tests cover a SCIM-driven event through each affected processor. |
| Sync log volume (about 10M rows per 30 days for a large tenant) | Narrow indexes, a GIN index on extracted `searchTerms` instead of full-text, hourly batched retention, asynchronous writes. Partitioning is noted as a follow-up if needed. |
| Duplicate users from concurrent IdP retries | A transaction-scoped advisory lock on `(teamId, lower(email))` before lookup and insert. |
| Global rate limiter throttling Entra bursts | `/scim/v2` is exempt from `defaultRateLimiter`, with its own per-token limiter. |
| Welcome link bypassing SSO for established accounts | The link works only for people who have never signed in. It is bound to email and `jwtSecret` and expires after 7 days. |
| Cross-workspace abuse through unverified allowed domains | Propagation requires a confirmed mutual link **and** a shared domain. Lookups are always scoped to the connected team. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
