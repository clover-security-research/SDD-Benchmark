# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync-scim` (spec directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Directory Sync lets an identity provider (Okta, Microsoft Entra ID, OneLogin, JumpCloud) provision people and groups into an Outline workspace over the SCIM 2.0 protocol. The primary requirements are: joiners get an account, role and groups before their first sign-in and a one-click welcome link; leavers are suspended in every company workspace and lose web and collaboration sessions within 60 seconds, while their API keys and OAuth authorizations keep working for a 14-day handover window; roles come from an explicit attribute or from a group-to-role mapping; and every provisioning request is recorded in a 30-day sync log that admins and directory managers can search and download.

Technical approach (from [research.md](./research.md)):

- Implement as a plugin, `plugins/directory-sync/`, following the `plugins/passkeys` pattern for server registrations (routers, processors, email templates) and client UI (Settings page, Members control).
- Put the domain logic, models, migrations and policies in the core `server/` tree, as `AGENTS.md` requires for models and policies. Core logic is reused by the plugin, not duplicated in it.
- Serve the SCIM protocol from a dedicated router at `/scim/v2` alongside the existing `oauth` and `mcp` routers. SCIM is an external protocol with its own bearer-token authentication, so it does not go through the `/api/` authentication middleware.
- Reuse the existing user provisioning, avatar upload task, group sync (`groupsSyncer`), suspension, collaboration invalidation, cron tasks, email pipeline and Redis rate limiter, and add the narrow changes listed in research.md.

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js (version as pinned by the repo's `package.json` engines), React 18 with MobX on the client.

**Primary Dependencies**: Koa with `@koa/router`, Sequelize with `sequelize-typescript`, Zod-based request validation via `server/middlewares/validate`, `jsonwebtoken` (existing), `rate-limiter-flexible` (existing via `server/utils/RateLimiter.ts`), Bull queues (existing), styled-components and `shared/components` on the client, React Email templates in `server/emails/templates`.

**Storage**: PostgreSQL (new tables `directory_connections`, `directory_role_mappings`, `directory_sync_logs`, and new columns on `users` and `groups`). Redis for the rate-limit counters (`Redis.ephemeralClient`) and the token-rotation cache where needed.

**Testing**: Vitest. Colocated `*.test.ts` files for server commands, models, policies, routes and the plugin. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. A SCIM conformance suite under `server/routes/scim/` exercises each supported request shape from spec FR-005 and the provider quirks in spec §Assumptions. Frontend component tests colocated under `plugins/directory-sync/client`.

**Target Platform**: Linux server (API and worker services in `server/services`), web browsers on desktop and mobile for the Settings UI.

**Project Type**: Web application (monorepo: `app/` React client, `server/` Koa API, `shared/`, `plugins/`).

**Performance Goals**:
- Provisioning request handling p95 under 200 ms for single-person operations (SCIM directory of 9,000 people checked every 40 minutes, SC-007).
- Session termination and new sign-in refusal within 5 s median and 60 s p99 (SC-001). Achieved by immediate suspension write plus collaboration and API invalidation, not by polling.
- Role mapping change re-evaluates all directory-managed people within 60 s (SC-006). Achieved by a background task processing users in batches.
- Log search and download of a filtered view within 2 minutes end to end (SC-005).

**Constraints**:
- Rate limit: 50 requests per second per token, refused with a retryable 429 (FR-033).
- Token: shown once; the previous token remains valid for 1 hour after rotation (FR-031).
- Welcome link: 7 days, reusable, stops working when the account is suspended (FR-017, Assumptions).
- Handover window: 14 days for API keys and OAuth authorizations of deactivated people (FR-020).
- Log retention: 30 days (FR-027). Tokens never stored or displayed in plain text (FR-028).
- Self-hosted requires no environment setting; an environment setting can hide the feature (FR-035).
- Each group membership PATCH of up to 1,000 members is atomic (spec edge cases).
- No Markdown documents other than those Spec Kit creates under `specs/`.

**Scale/Scope**: One connection per workspace. A company spans several workspaces that share an allowed domain. Up to 9,000 directory-managed people per workspace in the reference case; the design must not hold an in-memory list of all people.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: all principles and governance sections contain placeholders (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]` and so on). There are therefore no ratified principles to check against, and no gate can fail on constitution grounds.

Repository rules in `AGENTS.md` apply in place of the constitution and are checked in the design below:

| Repository rule (AGENTS.md) | How this design complies |
|---|---|
| Models in `server/models/`, migrations via Sequelize CLI | All new tables and columns are Sequelize models in `server/models/` with migrations created with `yarn sequelize migration:create`. |
| Policies in `server/policies/`, cancan-style checks | `server/policies/directoryConnection.ts` for manage/read, with the directory-manager rule. |
| Routes thin, logic in model methods or commands | SCIM and settings routes validate and call commands in `server/commands/directory*.ts`. |
| Request validation through validation middleware | Zod schemas in `server/routes/scim/schema.ts` and `plugins/directory-sync/server/api/schema.ts`. |
| Presenters for responses | `server/presenters/directoryConnection.ts` and `directorySyncLog.ts`. |
| Redis `ephemeralClient` for rate limits and locks | Rate limiter for SCIM tokens uses `Redis.ephemeralClient`. |
| Transactions for multi-table operations | Provisioning commands run in `sequelize.transaction`. |
| Email subscription and status checks in `beforeSend` | `WelcomeEmail`-style templates reload the recipient and return false when suspended (FR-015). |
| Slug and ID handling | Lookups use the loaded model's UUID for subsequent writes. |
| Case-insensitive account linking within the workspace | `lower(email) = lower(:email)` within `teamId` for create and lookup. |
| Secrets in environment variables; tokens never plain text | Token stored as a SHA-256 hash; `DIRECTORY_SYNC_ENABLED` env variable; no secrets committed. |
| Import limits and Zod validation on untrusted input | SCIM bodies have an explicit size limit and schema validation. |
| JSDoc on exported functions and classes | Required on all new exports. |

**Gate result**: PASS. No constitution violations exist, and the repository rules listed above are satisfied by the design. One deviation from a literal reading of AGENTS.md is recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── spec.md                      # Feature specification (input)
├── plan.md                      # This file (/speckit-plan output)
├── research.md                  # Phase 0 output (decisions and codebase findings)
├── data-model.md                # Phase 1 output (entities, fields, indexes, transitions)
├── quickstart.md                # Phase 1 output (validation guide)
├── contracts/
│   ├── scim-v2.openapi.yaml             # Phase 1 output: SCIM 2.0 provisioning contract
│   └── directory-sync-settings.openapi.yaml  # Phase 1 output: admin and manager settings contract
├── checklists/
│   └── requirements.md
└── tasks.md                     # Created later by /speckit-tasks, not by /speckit-plan
```

### Source Code (repository root)

```text
server/
├── models/
│   ├── DirectoryConnection.ts          # one per team; token hashes, expiries, default role
│   ├── DirectoryRoleMapping.ts         # group externalId -> role rule
│   ├── DirectorySyncLog.ts             # request/response record, 30-day retention
│   ├── User.ts                         # + directoryConnectionId, scimExternalId, directorySuspendedAt, flags
│   ├── Group.ts                        # + directoryManaged (read-only in Outline)
│   └── index.ts                        # register new models
├── migrations/
│   └── 2026MMDDHHMMSS-add-directory-sync.js   # tables, columns, partial and composite indexes
├── commands/
│   ├── directoryProvisionUser.ts       # create/link/update person, email rules, role calculation
│   ├── directorySuspendUser.ts         # suspend across company workspaces, end sessions, schedule welcome link
│   ├── directoryProvisionGroup.ts      # create/replace group membership in one transaction
│   ├── directoryRoleCalculator.ts      # explicit role > highest mapped group role > default
│   ├── directoryTokenRotation.ts       # generate, rotate, verify token with previous-token window
│   ├── directoryWelcomeLink.ts         # 7-day reusable sign-in token and link builder
│   └── directoryLogRecorder.ts         # redaction and persistence of sync log entries
├── policies/
│   └── directoryConnection.ts          # manage: admin or directory manager; delete: admin only
├── presenters/
│   ├── directoryConnection.ts
│   └── directorySyncLog.ts
├── queues/
│   ├── tasks/
│   │   ├── DirectoryRoleReevaluationTask.ts    # batched re-evaluation after mapping or default change
│   │   ├── DirectoryHandoverNotificationsTask.ts  # daily admin email (cron, Day interval)
│   │   └── CleanupOldDirectorySyncLogsTask.ts     # daily 30-day retention (cron)
│   └── processors/
│       └── DirectoryRoleChangeProcessor.ts     # listens to mapping/default-role events
├── routes/
│   └── scim/
│       ├── index.ts                    # Router mounted at /scim/v2 (added in server/routes/index.ts)
│       ├── schema.ts                   # Zod schemas for SCIM requests
│       ├── users.ts                    # /Users read, list, create, replace, patch, delete
│       ├── groups.ts                   # /Groups read, list, create, replace, patch, delete
│       ├── discovery.ts                # ServiceProviderConfig, ResourceTypes, Schemas
│       ├── middleware.ts               # bearer token auth, rate limit, sync log capture
│       └── scim.test.ts                # conformance tests for each provider's request shape
├── middlewares/
│   └── authentication.ts               # narrow change: API key and OAuth exception for directory handover window
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx       # heading and Get started button (FR-015, FR-016)
│   ├── DirectoryEmailChangedEmail.tsx  # "Your Outline sign-in email changed" (FR-018)
│   └── DirectoryHandoverEmail.tsx      # daily admin email with Reassign actions (FR-020)
├── env.ts                              # + DIRECTORY_SYNC_ENABLED (default true)
└── test/factories.ts                   # + directory connection and person factories

plugins/directory-sync/
├── plugin.json                         # id "directory-sync", priority, description
├── server/
│   ├── index.ts                        # PluginManager.add: API router, processors, email templates
│   └── api/
│       ├── directoryConnection.ts      # settings RPC: get, enable, token create/rotate, defaults, mapping
│       ├── directoryLogs.ts            # log list with filters; download as JSON
│       └── schema.ts
├── client/
│   ├── index.tsx                       # registers Settings → Directory sync and Members control
│   ├── scenes/DirectorySync.tsx        # page: connection, roles, log tabs
│   ├── components/
│   │   ├── TokenDisplay.tsx            # one-time token display with copy actions
│   │   ├── RoleMappingEditor.tsx
│   │   └── SyncLogTable.tsx            # filters, detail drawer, download
│   └── stores/DirectorySyncStore.ts    # MobX store (CoalescedFetch for fetches)
└── (no README: AGENTS.md forbids new .md files outside specs/)

app/
└── scenes/Settings/Members.tsx         # read-only role control with "Managed by <IdP>" (via plugin hook)

shared/
└── types/directorySync.ts              # DirectoryRole, DirectoryConnectionState enums used by client and server
```

Colocated `*.test.ts` files sit beside each source file. Mocks go in `__mocks__` folders.

**Structure Decision**: Web application monorepo. Core state and provisioning logic stay under `server/` (models, commands, policies, migrations, queue tasks, email templates) because `AGENTS.md` places models and policies there. The admin and manager user interface, the settings RPC, and the plugin registrations live in `plugins/directory-sync/` as `plugins/passkeys` does, so the feature can be hidden with `DIRECTORY_SYNC_ENABLED` without touching core. The SCIM protocol router is a core router at `/scim/v2`, following the `oauth` and `mcp` precedent, because its authentication is a separate bearer token rather than the `/api/` authentication chain.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution has no ratified principles, so there are no constitution violations to justify. Deviations from the simplest structure that are needed by the spec:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Plugin plus core split (`plugins/directory-sync/` and `server/`) | The spec requires a feature switch that can hide everything (FR-035), and the repo's plugin system provides that for UI and registrations, as passkeys does. Models and policies must stay in `server/` per AGENTS.md. | Everything in core would make the environment switch a set of scattered conditionals. Everything in the plugin would break the AGENTS.md rule that models live in `server/models/`. |
| Separate `/scim/v2` router outside `/api/` | SCIM clients authenticate with a per-workspace bearer token, and the `/api/` chain would try to parse it as a session JWT or API key. Its paths and error bodies are fixed by RFC 7644. | Mounting under `/api/` would need a new authentication branch inside the shared chain, which is riskier for every other endpoint. |
| Second token (previous) and its expiry on the connection row | FR-031 requires the previous token to remain valid for one hour after rotation, and that cannot be expressed with a single hash. | Storing a single hash would reject the identity provider's in-flight requests during rotation. |
| New `directory_sync_logs` table instead of reusing `events` | Logs must hold the full request and response bodies, be searched across JSON fields, and be deleted after 30 days. `events` is an audit log that is not built for that and has its own retention. | Reusing `events` would store large bodies in a table that is already heavily used, and would mix troubleshooting data with audit data. |
