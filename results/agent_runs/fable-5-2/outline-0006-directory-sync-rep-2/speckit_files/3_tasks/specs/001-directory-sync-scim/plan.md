# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync-scim` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a workspace's identity provider manage who is in Outline through a SCIM 2.0 service: create or link accounts, update profiles, suspend leavers and end all their access, push groups, and drive roles from an explicit attribute, group mapping or a default. Admins turn the feature on; admins and delegated directory managers generate the connection token, edit role mapping and read a redacted request/response log. Deactivated people's API keys and connected apps stop at once and can be reassigned by admins for 14 days.

Technical approach (details in [research.md](./research.md)):

- A dedicated Koa app mounted at `/scim/v2`, authenticated only by a per-workspace bearer token stored as a SHA-256 hash; the token alone selects the workspace and every query is scoped to it.
- Hand-written allow-list parsers for the supported SCIM filters and PATCH paths; no new dependencies.
- Core models: `DirectoryConnection`, `DirectoryRoleMapping`, `DirectoryGroupMember`, `DirectorySyncLog`; new columns on `User`; `ExternalGroup` extended to link to a connection.
- Suspension reuses the existing `suspendedAt` checks and `users.suspend` event pipeline, adds `directorySuspendedAt` and rotates the person's `jwtSecret`.
- Management RPC routes under `/api/directorySync.*` (app sessions only), a reusable 7-day Get started link at `/auth/directory.callback`, two email templates, four background tasks and a new **Settings → Directory sync** scene.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22 / 24 / 26 as pinned in `package.json` `engines`; React 19 on the client.

**Primary Dependencies**: Koa 3 with `@koa/router` and `koa-body`; Sequelize 6 with `sequelize-typescript`; zod 4 for request validation; Bull for queues; `rate-limiter-flexible` with ioredis; `jsonwebtoken`; React, MobX, styled-components, `react-i18next`. No new packages are added.

**Storage**: PostgreSQL (four new tables, new columns on `users` and `external_groups`, one new enum value on `events.authType`); Redis ephemeral client for rate limits and the "recently valid token" set only. No request bodies or credentials are placed in Redis.

**Testing**: Vitest, collocated `*.test.ts` files, run per file with `yarn test <path>`; server factories in `server/test/factories.ts`; `yarn tsc` and `yarn lint` (Oxlint) for static checks.

**Target Platform**: Linux server (cloud-hosted multi-workspace and self-hosted single-workspace), modern browsers for the settings UI.

**Project Type**: Web application — existing monorepo with `server/`, `app/`, `shared/`, `plugins/`.

**Performance Goals**: 50 requests per second per connection accepted (FR-008); sustain about 4 requests per second continuously with bursts of 25 for a 9,000-person workspace with no refusals (SC-005); deactivation effective on every access path within 5 s median and 60 s at the 99th percentile (SC-001); provisioning plus welcome email within one minute (SC-002); role re-evaluation after a mapping change within one minute (FR-021); sync log entry visible within one second (US1-3).

**Constraints**: A token never reads or changes another workspace (FR-004); each request is atomic (FR-009); token shown once and unrecoverable (FR-049); credentials never stored in the sync log or operational logs (FR-040, FR-056); log writing and email never delay or fail a provisioning request (FR-034, FR-039); up to 1,000 group members per request, all-or-nothing; sync log kept 30 days; repository conventions in `AGENTS.md` (no `any`, JSDoc on exports, early returns, row locks with `NO_KEY_UPDATE`, `afterCommit` scheduling, `Redis.ephemeralClient` for request-path limits).

**Scale/Scope**: Workspaces up to roughly 9,000 people; about 10 million sync log rows per large workspace per 30 days; 56 functional requirements across 9 user stories; roughly 15 SCIM endpoints, 14 management routes, 1 auth route, 2 email templates, 4 tasks, 1 settings scene with 5 tabs, 8 migrations.

No item is left as NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Because nobody was available to ratify one, the repository's checked-in rules (`AGENTS.md`) are used as the gates for this plan. This is recorded here as the decision the skill asks for.

| Gate (from `AGENTS.md`) | Initial | After design | Evidence |
|-------------------------|---------|--------------|----------|
| Existing stack and structure; Sequelize models in `server/models/`, policies in `server/policies/`, thin routes with commands, presenters for responses | Pass | Pass | Project Structure below; research R1 |
| Authorization checked before data access; cancan policies | Pass | Pass | Abilities in [contracts/management-api.md](./contracts/management-api.md); SCIM scope helper (research R6) |
| Credential-management routes limited to `AuthenticationType.APP` | Pass | Pass | Research R18 |
| Linking accounts by email uses exact case-insensitive equality within the workspace | Pass | Pass | Research R7 |
| Transactions for multi-table writes; `NO_KEY_UPDATE` row locks with `lock.of`; verified with separate transactions | Pass | Pass | Research R7, R23 |
| Optional background work scheduled from `afterCommit`, non-fatally | Pass | Pass | Research R10, R19 |
| Bulk changes that drive authorization or websocket processing are applied per item with request context | Pass | Pass | Research R8, R9 |
| Subscription/recipient checks in email `beforeSend` | Pass | Pass | Research R19, R20 |
| `Redis.ephemeralClient` for request-path limits; `rateLimiter` on sensitive endpoints | Pass | Pass | Research R4 |
| Secrets never stored in plain text; sensitive data never in logs or errors | Pass | Pass | Research R3, R15, R22 |
| Validation through schemas; consistent error responses | Pass | Pass | SCIM error format in [contracts/scim-api.md](./contracts/scim-api.md); zod schemas |
| Tests collocated, per-file runs, no new test directories; `// @vitest-isolate true` where `vi.mock` is used | Pass | Pass | Research R23; [quickstart.md](./quickstart.md) |
| No new Markdown files | Exempt | Exempt | Spec Kit documents under `specs/` are explicitly exempted by the task instructions; no other Markdown is created |
| Translation strings not added by hand; UI strings in US English with full grammar | Pass | Pass | UI contract |
| Pagination for large lists; indexes for query paths | Pass | Pass | [data-model.md](./data-model.md) indexes |

Result: no violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── scim-api.md
│   └── management-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change.

```text
shared/
├── types/auth.ts                    # AuthenticationType.DIRECTORY
├── types/plans.ts                   # PlanFeature.DirectorySync
├── types/team.ts                    # TeamPreference.DirectorySync
├── types/user.ts                    # DirectoryProvider enum
├── validations.ts                   # DirectorySyncValidation
└── utils/EventHelper.ts             # new audit event names

server/
├── env.ts                           # DIRECTORY_SYNC_ENABLED
├── services/web.ts                  # mount /scim/v2
├── middlewares/rateLimiter.ts       # default limiter skips /scim/
├── migrations/                      # + 8 migrations (see data-model.md)
├── models/
│   ├── DirectoryConnection.ts       # +
│   ├── DirectoryRoleMapping.ts      # +
│   ├── DirectoryGroupMember.ts      # +
│   ├── DirectorySyncLog.ts          # +
│   ├── User.ts                      # new columns, getters, directory sign-in token
│   ├── ExternalGroup.ts             # directoryConnectionId, nullable provider
│   ├── Group.ts                     # association usage only
│   ├── base/Model.ts                # no self-actor fallback for directory contexts
│   └── index.ts
├── policies/
│   ├── directorySync.ts             # + abilities on Team
│   ├── user.ts                      # managed-person restrictions
│   ├── group.ts                     # directory-group restrictions
│   └── utils.ts                     # isDirectorySyncAvailable, isDirectoryGroup
├── commands/
│   ├── directoryUserProvisioner.ts  # + create / link / update / (de)activate
│   ├── directoryGroupSyncer.ts      # + group create / update / members / delete
│   ├── directoryRoleEvaluator.ts    # + explicit → mapping → default
│   ├── directoryTokenRotator.ts     # + generate / rotate / revoke
│   ├── handoverReassigner.ts        # + API key and OAuth grant reassignment
│   ├── userRoleChanger.ts           # + extracted from users.update_role
│   └── userProvisioner.ts           # do not overwrite managed name/email
├── routes/
│   ├── scim/                        # +
│   │   ├── index.ts                 # Koa app, body parser, middleware order
│   │   ├── users.ts
│   │   ├── groups.ts
│   │   ├── discovery.ts
│   │   ├── schema.ts                # zod request schemas
│   │   ├── filter.ts                # allow-list filter parser
│   │   ├── patch.ts                 # allow-list PATCH interpreter
│   │   ├── errors.ts                # SCIM error helpers
│   │   ├── presenters.ts            # User / Group / ListResponse
│   │   └── middlewares/
│   │       ├── scimAuthentication.ts
│   │       ├── scimRateLimiter.ts
│   │       ├── scimErrorHandler.ts
│   │       └── scimLogger.ts        # redaction + post-response log write
│   ├── api/directorySync/           # + directorySync.ts, schema.ts, index.ts
│   ├── api/users/                   # grant/revoke manager; managed-person refusals
│   ├── api/groups/                  # directory-group refusals
│   ├── api/events/events.ts         # include directory events in audit log
│   ├── api/index.ts                 # register directorySync router
│   └── auth/directory.ts            # + Get started callback
├── presenters/
│   ├── directoryConnection.ts       # +
│   ├── directorySyncLog.ts          # +
│   ├── directoryRoleMapping.ts      # +
│   ├── handoverItem.ts              # +
│   ├── user.ts                      # title, managed/suspended-by/manager fields
│   └── event.ts                     # null actor
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx    # +
│   └── DirectoryHandoverEmail.tsx   # +
├── queues/
│   ├── processors/UserSuspendedProcessor.ts   # keep OAuth grants during handover
│   └── tasks/
│       ├── DirectoryRoleReevaluationTask.ts   # +
│       ├── DirectoryHandoverSummaryTask.ts    # + daily cron
│       ├── CleanupDirectoryHandoverTask.ts    # + daily cron
│       └── CleanupDirectorySyncLogsTask.ts    # + daily cron
├── utils/
│   ├── jwt.ts                       # getUserForDirectorySigninToken
│   ├── oauth/OAuthInterface.ts      # refuse suspended users on refresh
│   └── DirectorySyncRedactor.ts     # + header/body redaction and identifier extraction
└── types.ts                         # nullable actor on user/group events, new events

app/
├── models/
│   ├── DirectoryConnection.ts       # +
│   ├── DirectorySyncLog.ts          # +
│   ├── DirectoryRoleMapping.ts      # +
│   ├── User.ts                      # title, isDirectoryManaged, …
│   └── Event.ts                     # null actor label
├── stores/
│   ├── DirectoryConnectionsStore.ts # +
│   ├── DirectorySyncLogsStore.ts    # +
│   ├── DirectoryRoleMappingsStore.ts# +
│   └── RootStore.ts
├── scenes/Settings/
│   ├── DirectorySync/               # + index.tsx, Overview, Setup, Roles, Log, Handover
│   ├── components/                  # + ManagedBadge, DirectoryLogTable, ReassignDialog, TokenDialog
│   ├── Authentication.tsx           # on/off switch
│   ├── Users.tsx, components/UsersTable.tsx
│   └── Groups.tsx, GroupMembers.tsx
├── hooks/useSettingsConfig.ts       # Directory sync entry
├── hooks/useUserMenuActions.tsx     # Allow managing directory sync
└── actions/definitions/users.tsx
```

Tests are collocated with each new or changed file (`*.test.ts`), as the repository requires.

**Structure Decision**: Extend the existing monorepo in place. The SCIM protocol gets its own mount (`server/routes/scim/`, served at `/scim/v2`) because it is REST with its own authentication, error format and rate limits, while management follows the existing RPC pattern under `server/routes/api/directorySync/`. The feature is built in core rather than `plugins/` because it changes core models, policies and the authentication path and must exist on every installation (research R1).

## Design overview

### Request path for provisioning

```text
/scim/v2  →  instance switch (404 if off)
          →  body parser (1 MB, scim+json)
          →  scimErrorHandler (SCIM error format, no internals)
          →  scimAuthentication (hash lookup → connection → team; 401 / 429)
          →  scimRateLimiter (50/s per connection)
          →  scimLogger (captures request/response; writes after the response)
          →  route → zod schema → command inside one transaction
                       └─ FOR SHARE on the connection row, recheck "on"
```

Unauthenticated requests stop before `scimLogger`, so they never reach a workspace's log (FR-044).

### Security properties and where they are enforced

| Property | Enforcement |
|----------|-------------|
| Token selects exactly one workspace | `scimAuthentication` resolves `connection.teamId`; routes receive a scope object and never read a workspace from the request |
| No cross-workspace read or write | All SCIM queries go through helpers that require the scope's `teamId`; UUIDs validated before querying; member ids verified to belong to the team; tests with two teams sharing a domain (FR-004, SC-007) |
| Token unrecoverable | Only SHA-256 hash and last four characters stored; plaintext returned once; excluded from changesets, events, presenters and logs |
| Rotation and revocation | `previousTokenHash` with expiry; cleared on "end now" and on disable, under a row lock that excludes in-flight writes |
| Guessing | 256-bit tokens; per-address failure throttle that cannot lock out other tenants (research R4) |
| Log confidentiality | Redaction before persistence; access limited to `manageDirectorySync`; 30-day read filter and deletion |
| Delegation is narrow | `manageDirectorySync` is separate from admin; toggling, granting and reassignment stay admin-only; management routes accept app sessions only |
| Leaver access | Suspended check on every credential type; `jwtSecret` rotation; websocket and collaboration disconnect through `users.suspend`; OAuth refresh refuses suspended users |
| Sign-in link | Bound to account, email and secret; refused when suspended, unmanaged, feature off or older than 7 days |
| Managed fields | Policies deny name, email and role edits by any other path, including self-service and SSO overwrite |
| Last admin | Existing `User.checkRoleChange` hook under advisory lock; surfaced as `409` |

### Delivery order (input to `/speckit-tasks`)

1. **Foundation**: shared enums, env switch, migrations, models, policies, availability helper.
2. **US1 Connect**: enable/disable, token rotation, SCIM app skeleton with authentication, rate limiting, error format, discovery, sync log write, Setup and Overview tabs.
3. **US2 Joiner**: Users create/link/read/list/replace/patch, managed-field restrictions, `title`, avatar, SSO overwrite guard.
4. **US3 Leaver**: deactivate/reactivate/delete, secret rotation, OAuth handling, last-admin error.
5. **US4 Groups and roles**: Groups endpoints, directory membership, role evaluator, mappings, re-evaluation task, group restrictions, Roles tab.
6. **US5 Directory manager**: grant/revoke, permission matrix tests, members menu.
7. **US6 Log**: list/info/export, filters, retention task, Log tab.
8. **US7 Welcome email**: template, Get started callback.
9. **US8 Handover**: list/reassign, daily summary, clean-up task, Handover tab.
10. **US9 Multi-workspace**: isolation test suite across all endpoints (no new code expected).
11. **Cross-cutting**: audit events with null actor, metrics, IdP conformance and load checks from [quickstart.md](./quickstart.md).

### Risks

| Risk | Mitigation |
|------|------------|
| Processors assume a non-null `actorId` on user and group events | Type change to nullable forces compile-time review; tests feed directory events through `GroupUserNotificationsTask`, `WebsocketsProcessor`, `WebhookProcessor` |
| Changing `UserSuspendedProcessor` leaves OAuth grants for suspended people | Kept only when `directorySuspendedAt` is set; refresh refuses suspended users; clean-up after 14 days; tests for both paths |
| Sync log volume | Narrow indexes, `identifiers` array instead of text search, daily partitioned deletion; table can be partitioned by time later without contract changes |
| IdP behavior not covered by the allow-lists | Quirk fixtures per IdP in tests; conformance suites before general availability; unsupported input fails loudly in the sync log |
| `external_groups` constraint change affects sign-in group sync | Additive migration; existing rows satisfy the check; `groupsSyncer` tests extended |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
