# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scim-directory-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) provision Outline through SCIM 2.0: create or link accounts, update profiles, suspend and reactivate, push groups and decide roles, with a per-workspace sync log, a non-admin "directory manager" permission, multi-use welcome links, and opt-in propagation to mutually linked workspaces.

Technical approach (details in [research.md](./research.md)):

- A separate Koa app at `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` (same pattern as `/mcp`), authenticates hashed per-workspace bearer tokens, rate limits per connection on `Redis.ephemeralClient`, and implements RFC 7644 Users/Groups/discovery with a strict five-filter parser and IdP quirk normalisation.
- SCIM writes go through new commands in `server/commands/` (`directoryUserProvisioner`, `directoryUserUpdater`, `directoryUserSuspender`, `directoryGroupProvisioner`, `directoryGroupMembershipUpdater`) that run in one transaction, reuse `updateWithCtx` events (`users.suspend`, `groups.add_user`, …) with a new `AuthenticationType.Directory`, so existing processors disconnect sessions and collaboration, and existing hooks enforce last-admin protection.
- New tables `directory_connections`, `directory_role_mappings`, `directory_sync_logs`, `team_links`, `directory_cache_versions`; new `users` columns (external id, directory markers, title, manager flag); `external_groups` extended to link directory groups ([data-model.md](./data-model.md)).
- Role resolution, log redaction and filter parsing are pure, unit-tested helpers. Re-evaluation, propagation to linked workspaces, admin notices and log cleanup are background tasks scheduled after commit.
- Settings UI scene "Directory sync" (overview, connection, roles, sync log, linked workspaces), read-only "Managed by <IdP>" controls in member and group settings, and a welcome-link sign-in route under `/auth`.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27` (per `package.json`); React for the web client.

**Primary Dependencies**: Koa + `@koa/router` + `koa-body` (SCIM app and RPC API), Sequelize / `sequelize-typescript` (models, migrations), `zod` (request validation via `validate()` middleware and SCIM payload schemas), `rate-limiter-flexible` with ioredis (`Redis.ephemeralClient`), `jsonwebtoken` (welcome link), Bull queues via `BaseTask`/`CronTask`/`BaseProcessor`, React + MobX + styled-components on the client. No new runtime dependency is required (research R17 rejects a SCIM filter library).

**Storage**: PostgreSQL (new tables and columns in [data-model.md](./data-model.md)); Redis for rate limiting, list-response cache and `lastRequestAt` debounce.

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `*.test.ts`, server route tests via `getTestServer()` and factories in `server/test/factories.ts`; recorded IdP request fixtures for Okta, Entra ID, JumpCloud and OneLogin.

**Target Platform**: Linux server (cloud and self-hosted Docker), evergreen desktop and mobile browsers for settings UI.

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`).

**Performance Goals**: Deactivation to full loss of access median < 5 s, p99 < 60 s (SC-001); 9,000-person directory polled every 40 minutes (~4 req/s) with 99% of responses < 1 s and no `429` (SC-005); 50 req/s per connection ceiling (FR-005); role re-evaluation of all managed people within one minute (FR-022).

**Constraints**: Every SCIM write atomic (FR-010); log writes must not delay responses (FR-038); no stale list results after any commit from any source (FR-042); no cross-workspace reads or writes outside accepted links (SC-008); tokens and passwords never stored in plaintext or logs (FR-003, FR-038); group membership requests up to 1,000 changes in one transaction (FR-026).

**Scale/Scope**: Workspaces up to ~10,000 people and a few thousand groups per connection; 30 days of sync logs (~170k rows per busy connection at 4 req/s polling bursts); ~5 new tables, ~25 new server files, ~15 new client files, 4 IdPs.

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remains (see research R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only, no ratified principles). Decision: use the repository's binding rules in `AGENTS.md` as the governing constitution for this gate, since they are the project's checked-in, enforced conventions.

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Use existing monorepo structure (`server/`, `app/`, `shared/`, `plugins/`); no new test directories | PASS | PASS | All files go into existing directories; tests are collocated. |
| G2 | TypeScript strict, no `any`, avoid `unknown`/assertions; JSDoc on exported functions; named exports for new classes/components | PASS | PASS | SCIM payloads parsed with zod into typed interfaces; helpers documented. Untrusted JSON is typed via zod output, not `unknown` casts. |
| G3 | Sequelize models in `server/models/`, migrations via CLI, transactions for multi-table work, indexes for queries | PASS | PASS | Five tables, indexes listed in data-model; all SCIM writes in one transaction. |
| G4 | Row locks: `LOCK.NO_KEY_UPDATE` with `lock.of` when joins exist | PASS | PASS | User/group rows locked `NO_KEY_UPDATE` for suspension and membership updates; existing advisory lock for last-admin. |
| G5 | Replace JSON/array attributes instead of mutating; `Op.and` for combined filters | PASS | PASS | `issues`, `notes`, `subjects` always assigned new arrays; log filters combined with `Op.and`. |
| G6 | Background work depending on a transaction scheduled from `afterCommit`, non-fatal | PASS | PASS | Re-evaluation, propagation, avatar import, suspension notice, welcome email scheduled after commit with non-fatal scheduling. |
| G7 | API: validation middleware + schemas, presenters, thin routes, commands for multi-model logic | PASS | PASS | Admin API in `server/routes/api/*` with `schema.ts` and presenters; SCIM handlers delegate to commands. |
| G8 | Account email/credential management routes use `AuthenticationType.APP` | PASS | PASS | Token rotation, manager grants, enable/disable and linking restricted to APP auth. |
| G9 | Linking accounts by email: exact case-insensitive equality within the workspace | PASS | PASS | FR-012 lookup and linked-workspace matching use lowercased exact equality. |
| G10 | Authorization via cancan policies in `server/policies/`; verify permissions before data access | PASS | PASS | New `directoryConnection` and `teamLink` policies; group and user policies extended. |
| G11 | `Redis.ephemeralClient` for request-path caches, rate limits, locks | PASS | PASS | Rate limiter, list cache, debounce all on ephemeral client. |
| G12 | Bulk deletions that drive WebSocket/auth processing load models and delete each with request context | PASS | PASS | Group delete and membership removal emit per-item events with directory context. |
| G13 | Security: sanitize input, never store secrets in plaintext, log sanitization filters credentials case/underscore/hyphen-insensitively, enforce body limits while reading | PASS | PASS | Hashed tokens; `DirectoryLogRedactor` normalises key names; 2 MB body limit at parser; stored bodies capped. |
| G14 | Emails gated by subscription re-check in `beforeSend` | PASS | PASS | Suspension notice re-checks recipient is an active admin; welcome emails are transactional. |
| G15 | UI: functional components, `observer` with stable props, `useComputed`, no `useLocation` in persistent layout, a11y, no manual translation strings | PASS | PASS | New scene only; tabs with ARIA roles; strings via `t()`. |
| G16 | Do not create new markdown files (repo rule) | PASS (exempt) | PASS (exempt) | Only Spec Kit documents under `specs/` are created, which the user explicitly exempted. No markdown in source tree. |
| G17 | Server tests using `vi.mock` start with `// @vitest-isolate true` | PASS | PASS | Applied to tests that mock mailer or Redis. |

Result: **PASS** — no violations; Complexity Tracking is empty.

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
│   ├── admin-api.md
│   └── ui-and-email.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/auth.ts                         # + AuthenticationType.Directory
├── types/plans.ts                        # + PlanFeature.DirectorySync
└── types/directory.ts                    # new: DirectoryProvider, issue/log filter types

server/
├── env.ts                                # + DIRECTORY_SYNC_ENABLED, DIRECTORY_SYNC_ROLLOUT_TEAM_IDS
├── migrations/                           # new tables, users/external_groups columns, events.authType value
├── models/
│   ├── DirectoryConnection.ts            # new
│   ├── DirectoryRoleMapping.ts           # new
│   ├── DirectorySyncLog.ts               # new
│   ├── DirectoryCacheVersion.ts          # new
│   ├── TeamLink.ts                       # new
│   ├── User.ts                           # + directory columns, title, directoryManager, cache-version hook
│   ├── ExternalGroup.ts                  # nullable authenticationProviderId, + directoryConnectionId
│   ├── Group.ts, GroupUser.ts            # + cache-version hooks
│   └── index.ts                          # export new models
├── scim/                                 # new: protocol helpers (pure, unit-tested)
│   ├── filter.ts                         # five-expression filter parser
│   ├── schemas.ts                        # zod schemas for User/Group/PatchOp incl. IdP quirks
│   ├── patch.ts                          # PatchOp → normalised attribute changes
│   ├── errors.ts                         # SCIM error types and mapping from server/errors
│   └── presenters.ts                     # User/Group/ListResponse/discovery documents
├── routes/scim/                          # new Koa app mounted at /scim/v2
│   ├── index.ts                          # app, body parser, auth, rate limit, sync-log middleware
│   ├── users.ts, groups.ts, discovery.ts
│   └── *.test.ts, compat.test.ts         # protocol + IdP fixture tests
├── services/web.ts                       # mount("/scim/v2", scim)
├── commands/
│   ├── directoryUserProvisioner.ts       # create or link (FR-012, FR-024)
│   ├── directoryUserUpdater.ts           # profile/email/role/active (FR-013–FR-018)
│   ├── directoryUserSuspender.ts         # suspend/reactivate semantics (FR-017/018/033)
│   ├── directoryGroupProvisioner.ts      # create/rename/delete groups (FR-025/027)
│   ├── directoryGroupMembershipUpdater.ts# ≤1,000 atomic member ops (FR-026)
│   ├── directoryConnectionUpdater.ts     # enable/disable/rotate/update/mappings
│   └── teamLinker.ts                     # request/accept/remove links (FR-035)
├── utils/
│   ├── DirectoryRoleResolver.ts          # FR-021/FR-024
│   ├── DirectoryLogRedactor.ts           # FR-038
│   ├── DirectorySyncHelper.ts            # availability, token generation/lookup, cache version
│   └── jwt.ts                            # + getUserForDirectoryWelcomeToken
├── policies/
│   ├── directoryConnection.ts, teamLink.ts   # new
│   ├── user.ts, group.ts, team.ts            # managed-by restrictions, manageDirectorySync
├── presenters/
│   ├── directoryConnection.ts, directorySyncLog.ts, teamLink.ts   # new
│   ├── user.ts, group.ts, event.ts           # + directory fields, "Directory sync" actor
├── routes/api/
│   ├── directorySync/                    # new (index.ts, directorySync.ts, schema.ts, test)
│   ├── directorySyncLogs/                # new
│   ├── teamLinks/                        # new
│   ├── users/users.ts, groups/groups.ts  # managed-by checks, users.updateDirectoryManager
│   └── index.ts                          # register routers
├── routes/auth/index.ts                  # + /auth/directory.welcome
├── queues/
│   ├── processors/UserSuspendedProcessor.ts, UserDemotedProcessor.ts   # keep credentials on directory suspension
│   └── tasks/
│       ├── DirectoryRoleReevaluationTask.ts
│       ├── DirectoryPropagationTask.ts
│       ├── DirectorySuspensionNoticeTask.ts
│       ├── CleanupDirectorySyncLogsTask.ts
│       └── CleanupDemotedUserTask.ts      # + preserveCredentials
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx
│   └── DirectorySuspensionNoticeEmail.tsx
└── test/factories.ts                     # + buildDirectoryConnection, buildDirectorySyncLog, buildTeamLink

app/
├── hooks/useSettingsConfig.ts            # + Directory sync entry
├── scenes/Settings/DirectorySync.tsx     # new scene
├── scenes/Settings/components/DirectorySync/   # Overview, Connection, Roles, SyncLog, LinkedWorkspaces, TokenDialog
├── scenes/Settings/components/UsersTable.tsx, GroupsTable.tsx, GroupDialogs.tsx  # managed-by badges/read-only
├── components/UserHoverCard.tsx          # title
├── models/DirectoryConnection.ts, DirectorySyncLog.ts, TeamLink.ts, User.ts, Group.ts
├── stores/DirectoryConnectionsStore.ts, DirectorySyncLogsStore.ts, TeamLinksStore.ts, RootStore.ts
└── scenes/Login/                         # directory-welcome-invalid notice
```

**Structure Decision**: Implement in core (`server/`, `app/`, `shared/`) rather than as a plugin, because SCIM needs a root-level mount outside `/api` that `PluginManager` cannot provide, and the feature changes core models, policies, authentication-adjacent processors and member settings (research R1). Protocol logic is isolated in `server/scim/` and `server/routes/scim/` so it is testable without the HTTP layer.

## Implementation phases (for /speckit-tasks)

Ordered by spec priority; each phase is independently testable.

1. **Foundation**: shared types, env flags, migrations and models (connection, users columns, external_groups, sync log, cache version, team links), factories, `DirectorySyncHelper`, `AuthenticationType.Directory`.
2. **US3 – Connection and access (P1)**: admin API (`directorySync.*`), policies including directory manager, SCIM app skeleton with auth, rate limit, sync-log middleware and discovery endpoints, settings Overview/Connection tabs.
3. **US2 – Provisioning (P1)**: SCIM Users read/list/create/replace/patch, filters, IdP quirks, role resolution with default role, welcome email and `/auth/directory.welcome`.
4. **US1 – Deprovisioning (P1)**: suspension/reactivation semantics, credential-preserving processors, suspension notice email, "Suspended by <IdP>" UI.
5. **US4 – Roles (P2)**, **US5 – Groups (P2)**, **US7 – Profile/email changes (P2)**, **US6 – Sync log UI, filters, export, cleanup (P2)**, list cache (FR-042).
6. **US8 – Linked workspaces (P3)**, **US9 – Turn off (P3)**.
7. **Polish**: IdP compatibility fixtures (SC-002), performance check (SC-005), audit-log presentation, quickstart validation.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Existing suspension cleanup deletes API keys / OAuth authorizations, violating FR-034 | Event data `source: "directory"` makes `UserSuspendedProcessor` and `CleanupDemotedUserTask` skip credential deletion; regression tests for both paths (research R6). |
| Directory manager escalates to Admin via token control | FR-024 enforced in policy and handler; rotation admin-only while admin assignment is on (R2, R8). |
| Cross-workspace data exposure via allowed domains | Explicit mutual links + shared-domain re-check; responses scoped to connected workspace (R10). |
| Stale SCIM list cache | Transactional per-team version row (R16) with tests across SCIM, admin, SSO group sync and propagation writers. |
| Sync log growth / secret leakage | 30-day cleanup, body caps, redactor unit tests, DB check in quickstart (R15). |
| `external_groups` constraint change breaks sign-in group sync | Migration keeps existing rows valid; `groupsSyncer` filters by `authenticationProviderId`; existing `groupsSyncer.test.ts` and `SyncUserGroupsTask.test.ts` must pass. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
