# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync-scim` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

## Summary

Add a SCIM 2.0 service to the Outline server so an identity provider can create, update, suspend, reactivate and group people, plus a **Directory sync** settings area (token, role mapping, overview, sync log) and a delegated "directory manager" permission.

Technical approach (details in [research.md](./research.md)):

- A standalone Koa sub-app mounted at `/scim/v2` in `server/services/web.ts` (next to `/api`, `/mcp`), with its own bearer-token auth (token hash → `DirectoryConnection` → workspace), per-token rate limit, SCIM error format, and a request-logging middleware that writes asynchronously.
- New core models (`DirectoryConnection`, `DirectorySyncLog`) and new columns on `users` and `groups`, added by Sequelize migrations. All provisioning logic lives in `server/commands/` and is shared by the SCIM routes; routes stay thin.
- Suspension goes through one command that, in a single transaction, suspends the user, rotates `jwtSecret` (ends sessions, collaboration tokens, welcome links), revokes API keys and OAuth authorizations, and emits the existing `users.suspend` event (websocket disconnect) plus a one-per-suspension admin notification email.
- Roles are derived by a pure `resolveDirectoryRole` function and re-evaluated by a background task when mapping or group membership changes.
- Welcome / email-changed emails carry a stateless signed "directory welcome" token verified by a new `/auth/directory.welcome` route that issues a normal session.
- List/lookup caching uses a per-workspace version counter in Redis (`Redis.ephemeralClient`) bumped by Sequelize model hooks on `User`, `Group` and `GroupUser`, so changes from any source invalidate it.
- UI: a new settings page under `app/scenes/Settings/DirectorySync/` (Overview, Roles, Token, Log tabs) registered in `useSettingsConfig`, a "Managed by <IdP>" badge and read-only fields in the Members settings, and a directory-manager toggle on the user menu for admins.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js per `.nvmrc`/`package.json` engines

**Primary Dependencies**: Koa + `@koa/router`, Sequelize + sequelize-typescript, Zod (validation), React + MobX + styled-components, `rate-limiter-flexible` (existing `RateLimiter`), BullMQ-based tasks/processors, `jsonwebtoken` (existing `JWT` helper), existing email templates (`BaseEmail`)

**Storage**: PostgreSQL (new tables `directory_connections`, `directory_sync_logs`; new columns on `users`, `groups`); Redis for rate limiting and the list cache version counters

**Testing**: Vitest (`yarn test <file>`); server tests use `@server/test/factories` and `getTestServer`; collocated `*.test.ts`

**Target Platform**: Linux server (self-hosted and cloud), modern browsers for the settings UI

**Project Type**: Web application monorepo (`server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: Revocation complete ≤ 60 s (median < 5 s); 50 req/s/token sustained; 95% of repeated lookups < 1 s for a 9,000-person directory; sync log writes never add latency to the response

**Constraints**: Strict workspace isolation per token; no credential recoverable from logs; log bodies size-capped (64 KB each); group push of up to 1,000 members is atomic; no new Markdown files outside `specs/`

**Scale/Scope**: ~9,000 users per workspace, 30-day log retention, 4 IdPs (Okta, Entra ID, JumpCloud, OneLogin)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no enforceable principles. Decision (recorded, no one available to ask): the binding project rules in `AGENTS.md` serve as the constitution for this plan. Gates derived from it:

| Gate (AGENTS.md) | Status | How the plan complies |
|---|---|---|
| Thin API routes; logic in models/commands | PASS | SCIM routes call `server/commands/directory/*` |
| Zod validation middleware + presenters | PASS | `server/routes/scim/schema.ts`, `presenters/` |
| Policies for authorization, admin-only vs manager actions | PASS | `server/policies/directoryConnection.ts`, `team.ts` additions |
| Transactions for multi-table ops; `afterCommit` for optional background work, non-fatal scheduling | PASS | Suspension and group-push commands run in one transaction; emails/tasks scheduled in `afterCommit` |
| Row locks `NO_KEY_UPDATE` with `lock.of` for non-key updates | PASS | User and group row locks in commands |
| Slug/ID rule: use canonical `id` after lookup | N/A | SCIM uses UUIDs; ids from other workspaces → 404 |
| Redis ephemeral client for request-path caches/rate limits | PASS | Rate limit + cache version counters use `Redis.ephemeralClient` |
| Atomic single-use semantics for auth artifacts | PASS | Welcome token is multi-use by spec; revocation is stateless (claims checked against current user state) |
| Account-linking by email uses exact case-insensitive equality within workspace | PASS | `lower(email)` match scoped to `teamId` |
| API-key auth must not change login credentials | PASS | Directory settings routes use `AuthenticationType.APP`; SCIM uses its own token type |
| Never log/persist credentials; sanitize | PASS | `redactSyncLog` helper, password attribute dropped before any persistence |
| Bounded reads of untrusted bodies | PASS | Body parser limit + stored copy cap |
| JSDoc for exported functions, named exports, exports at top | PASS | Enforced in tasks |
| Subscription/notification emails check in `beforeSend` | PASS | Admin notice and welcome emails implement `beforeSend` (recipient still active/exists) |
| Async-work: Tests for failure paths (`Promise.allSettled` in retryable tasks) | PASS | Role re-evaluation task is idempotent, per-user failures collected |
| UI: observer/memo rules, no `useLocation` in persistent components | PASS | Settings page only |
| Tests colocated; `vi.mock` tests carry `// @vitest-isolate true` | PASS | Convention noted in tasks |

No violations; Complexity Tracking is empty. Post-design re-check (after Phase 1): still PASS — see end of [research.md](./research.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── scim-api.md      # SCIM 2.0 service contract (/scim/v2)
│   ├── directory-api.md # RPC endpoints used by the settings UI (/api/directory.*)
│   └── events-and-emails.md # events, emails, welcome-link route
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
server/
├── env.ts                                  # DIRECTORY_SYNC_ENABLED (default true)
├── migrations/                             # users/groups columns; directory_connections; directory_sync_logs
├── models/
│   ├── DirectoryConnection.ts              # token hashes, role mapping, idp, enabled
│   ├── DirectorySyncLog.ts                 # redacted request/response record
│   ├── User.ts                             # + externalId, directoryConnectionId, title, isDirectoryManager; cache-version hook
│   └── Group.ts / GroupUser.ts             # + externalId, directoryConnectionId; cache-version hooks
├── commands/directory/
│   ├── userProvisioner.ts                  # create/link/update, email change, profile
│   ├── userSuspender.ts                    # suspend + revoke credentials + notify
│   ├── groupProvisioner.ts                 # create/replace/patch groups atomically
│   ├── roleResolver.ts                     # explicit > mapped (highest) > default
│   └── welcomeLink.ts                      # sign / verify directory-welcome token
├── routes/scim/
│   ├── index.ts                            # Koa app mounted at /scim/v2
│   ├── middlewares/ (authenticate, rateLimit, syncLog, scimErrors)
│   ├── users.ts, groups.ts, discovery.ts   # ServiceProviderConfig, ResourceTypes, Schemas
│   ├── filter.ts, patch.ts                 # restricted filter parser; PATCH normalizer (Entra/Okta/OneLogin/JumpCloud)
│   ├── presenters/ (user.ts, group.ts, listResponse.ts)
│   └── schema.ts                           # Zod
├── routes/api/directory/                   # directory.info/enable/disable/update/generateToken/mapping/logs/logs.download
├── routes/auth/ (or plugin-free auth route)# GET /auth/directory.welcome
├── policies/directoryConnection.ts         # + team.ts / user.ts ability changes
├── emails/templates/                       # DirectoryWelcomeEmail, DirectoryEmailChangedEmail, DirectoryEmailChangedOldAddressEmail, DirectoryAccessRevokedEmail
├── queues/tasks/                           # DirectoryRoleReevaluationTask, CleanupDirectorySyncLogsTask
├── queues/processors/                      # UserSuspendedProcessor stays; directory event fan-out is in the command
└── utils/DirectoryCache.ts                 # per-team version counter + cached list helper

shared/
├── types/ (DirectoryIdp enum, DirectoryRoleMapping, PlanFeature.DirectorySync)
└── validations.ts                          # token/mapping limits

app/
├── scenes/Settings/DirectorySync/          # Overview, Roles, Token, Log tabs (+ components/)
├── scenes/Settings/Users.tsx + components  # "Managed by" badge, read-only fields
├── stores/DirectoryConnectionsStore.ts, models/DirectoryConnection.ts, models/DirectorySyncLog.ts
└── hooks/useSettingsConfig.ts              # register route, gate by policy

server tests: colocated *.test.ts next to each file above (SCIM route tests via getTestServer; command and helper unit tests)
```

**Structure Decision**: Core (non-plugin) implementation within the existing monorepo layout. Plugins mount only under `/api`, while SCIM needs a separate base URL (`/scim/v2`) and deep integration with `User`, `Group`, policies and sessions. Operator disablement is by the `DIRECTORY_SYNC_ENABLED` environment variable, cloud gating by a new `PlanFeature.DirectorySync` entitlement.

## Complexity Tracking

No constitution violations to justify.
