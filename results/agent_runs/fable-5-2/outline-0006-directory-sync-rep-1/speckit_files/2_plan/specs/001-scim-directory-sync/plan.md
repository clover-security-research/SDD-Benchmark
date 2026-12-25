# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-scim-directory-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scim-directory-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a company's identity provider create, update, suspend and group people in an Outline workspace through SCIM 2.0, with roles driven by the directory, a redacted request log for troubleshooting, a delegated "directory manager" permission, and optional fan-out of lifecycle changes to explicitly linked workspaces.

Technical approach:

- A new Koa app mounted at `/scim/v2` (alongside `/api`, `/mcp`, `/oauth`) authenticates a hashed workspace token, applies its own rate limiters, and serves hand-written SCIM Users, Groups and discovery endpoints. Each write runs in one transaction and reuses the existing `User` and `Group` models, their hooks and their events.
- Management is an RPC router `directorySync.*` under `/api`, session-only, guarded by new cancan policies.
- Eight new tables and six columns on `users` hold connections, mappings, pushed groups and their membership, links, the sync log, welcome links and handover items ([data-model.md](./data-model.md)).
- Deactivation suspends through the existing `users.suspend` path and, in the same transaction, rotates the session secret and revokes API keys and OAuth authorizations.
- Background work (role re-evaluation, handover digest, log and link clean-up, token-owner alert) uses the existing task, cron and processor framework.
- A settings screen, read-only controls and badges in member and group settings, and a job title on profiles are added to the React client.

Twenty design decisions and the code findings behind them are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22, 24 or 26, for server, client and shared code

**Primary Dependencies**: Koa 3 and `@koa/router`, Sequelize 6 with `sequelize-typescript`, zod 4, Bull on Redis (`ioredis`), `rate-limiter-flexible`, React 19, MobX 6, styled-components. No new runtime dependency is added (research R5).

**Storage**: PostgreSQL (eight new tables, new columns and indexes on `users`, `groups`, `group_users`); Redis ephemeral client for rate limiters

**Testing**: Vitest (`yarn test <file>`), collocated `.test.ts` files, factories in `server/test/factories.ts`

**Target Platform**: Linux server; the same build serves the cloud service (multi-workspace) and self-hosted installations (single workspace)

**Project Type**: Web application, existing monorepo (`server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: Deactivation to no access: median under 5 s, 99th percentile under 60 s (SC-001). 50 requests per second per token without throttling; 25-per-second bursts from a 9,000-person directory every 40 minutes with no 429 (SC-005). Sync log entry visible within 1 s of the response (SC-006). Role re-evaluation for every managed person within 60 s of a mapping change (SC-011).

**Constraints**: Each SCIM request applies entirely or not at all and the response shows the committed state. Tokens are unrecoverable once stored. Passwords and credentials never reach storage or logs. No request crosses a workspace boundary without an approved link. Sync log retention 30 days, handover window 14 days, welcome link 7 days, previous token 1 hour.

**Scale/Scope**: Workspaces up to about 10,000 people; group membership requests of up to 1,000 members; 7 SCIM resource endpoints plus discovery; about 20 management endpoints; one settings scene with five sections; 4 new email templates.

No item is left as NEEDS CLARIFICATION. Two judgment calls are flagged **Needs confirmation** in research.md (R11 Viewer fallback, R15 linked-workspace skip rule) and the spec's ten departures from the PRD remain unconfirmed by the PRD's author; none blocks task generation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholders and no ratified principle, so it defines no gate. Planning did not invent a constitution. The repository's checked-in `AGENTS.md` is the binding guidance and is used as the gate source.

| Gate (from `AGENTS.md`) | Status | How the design meets it |
|---|---|---|
| No new Markdown files | Pass, with the stated exception | Only Spec Kit documents under `specs/` are created, as the request explicitly allows. No other `.md` file is planned. |
| Thin routes; logic in models or commands | Pass | SCIM and RPC handlers call `directoryUserProvisioner`, `directoryUserSuspender`, `directoryGroupSyncer`, `userRoleChanger`. |
| Validation middleware and schemas; presenters | Pass | zod schemas per route; `presentScimUser`, `presentScimGroup`, `presentDirectoryConnection`, `presentDirectorySyncLog`. |
| Policies for authorization | Pass | `server/policies/directorySync.ts`; new abilities on `User`, `Group`, `Team`. |
| Transactions for multi-table operations | Pass | One transaction per SCIM write, including linked-workspace changes. |
| Row locks `NO_KEY_UPDATE` with `lock.of` | Pass | Used when loading people and groups for update. |
| Background work scheduled from `afterCommit`, non-fatal | Pass | Role re-evaluation, emails, avatar import. |
| `Redis.ephemeralClient` for rate limits | Pass | Both SCIM limiters. |
| `rateLimiter` on sensitive endpoints | Pass | Token rotation, link requests, welcome route, failed SCIM authentication. |
| Credential routes are `AuthenticationType.APP` only | Pass | All of `directorySync.*`. |
| Email linking uses exact case-insensitive equality within the workspace | Pass | Research R8. |
| Per-item deletes for changes that drive authorization or websockets | Pass | Group membership changes create and destroy `GroupUser` rows one by one with context (R10). |
| Subscription and recipient checks in `beforeSend` | Pass | Every new template reloads its recipient. |
| Independent filters combined with `Op.and` | Pass | Sync log filters. |
| Limits enforced while reading untrusted bodies | Pass | Body size limit on the SCIM parser; photo import reuses the bounded, filtered fetch. |
| Log sanitization; no sensitive data in errors | Pass | `ScimRedactor` before storage; operational line has no query, headers or body; SCIM errors carry generic details. |
| Never store sensitive data in plain text | Pass | Token and welcome link stored as SHA-256 only; passwords discarded. |
| Never use `any`; avoid assertions; JSDoc on exports; class member order | Pass (enforced in implementation and review) | |
| Collocated tests; no new test directories; `// @vitest-isolate true` when mocking | Pass | Tests sit next to the code in the new source directories. |
| Do not add translation strings manually | Pass | Strings are written in components and extracted. |
| License controls are not bypassed | Pass | Existing entitlements (Guests, AuditLog, GroupSync) are untouched. Self-hosted availability of this new feature is what FR-015 specifies (R2). |

**Post-design re-check (after Phase 1)**: no violations. Complexity Tracking is empty.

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
│   └── management-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
server/
├── routes/
│   ├── scim/                          # NEW: Koa app mounted at /scim/v2
│   │   ├── index.ts                   # app, body parser, middleware order, router
│   │   ├── users.ts, groups.ts, discovery.ts
│   │   ├── schema.ts                  # zod request schemas and IdP shape normalization
│   │   ├── middlewares/
│   │   │   ├── scimAuthentication.ts  # token → connection → DirectoryScope, uniform 401
│   │   │   ├── scimRateLimiter.ts     # failed-auth (per address) and per-token limiters
│   │   │   ├── scimErrorHandler.ts    # SCIM error bodies
│   │   │   └── scimSyncLog.ts         # redact and record after the response
│   │   ├── ScimFilter.ts, ScimPatch.ts, ScimRedactor.ts, ScimAttributes.ts
│   │   └── *.test.ts
│   ├── api/
│   │   ├── directorySync/             # NEW: directorySync.ts, schema.ts, index.ts, test
│   │   ├── users/users.ts             # managed-field refusals, suspensionSource, userRoleChanger
│   │   ├── groups/groups.ts           # pushed groups refused
│   │   ├── events/events.ts           # include directory-attributed events
│   │   └── index.ts                   # register directorySync router
│   └── auth/                          # NEW route: directory.welcome
├── models/
│   ├── DirectoryConnection.ts, DirectoryRoleMapping.ts, DirectoryGroup.ts,
│   │   DirectoryGroupMember.ts, DirectoryWorkspaceLink.ts, DirectorySyncLog.ts,
│   │   DirectoryWelcomeLink.ts, DirectoryHandoverItem.ts          # NEW
│   ├── User.ts, Group.ts, GroupUser.ts, Team.ts, index.ts         # changed
├── migrations/                        # NEW migrations, see data-model.md
├── commands/
│   ├── directoryUserProvisioner.ts    # NEW: create or link, profile, email change, fan-out
│   ├── directoryUserSuspender.ts      # NEW: suspend, rotate secret, revoke, handover items
│   ├── directoryUserActivator.ts      # NEW
│   ├── directoryGroupSyncer.ts        # NEW: pushed groups and membership
│   ├── userRoleChanger.ts             # NEW: extracted from users.update_role
│   ├── userProvisioner.ts, userInviter.ts, accountProvisioner.ts  # lock + managed fields
├── policies/
│   ├── directorySync.ts               # NEW
│   ├── user.ts, group.ts, team.ts, index.ts                       # changed
├── presenters/
│   ├── scimUser.ts, scimGroup.ts, directoryConnection.ts, directorySyncLog.ts,
│   │   directoryWorkspaceLink.ts, directoryHandoverItem.ts        # NEW
│   ├── user.ts, group.ts, team.ts, event.ts                       # changed
├── queues/
│   ├── tasks/DirectoryRolesReevaluateTask.ts, DirectoryHandoverDigestTask.ts,
│   │   CleanupDirectorySyncLogsTask.ts, CleanupDirectoryLinksTask.ts   # NEW
│   └── processors/DirectoryTokenOwnerProcessor.ts                 # NEW
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx, DirectoryEmailChangedEmail.tsx,
│   │   DirectoryHandoverEmail.tsx, DirectoryTokenOwnerEmail.tsx   # NEW
├── utils/
│   ├── DirectorySyncHelper.ts         # NEW: availability, token generation and hashing
│   ├── DirectoryScope.ts              # NEW: connected + approved linked workspaces, scoped look-ups
│   └── DirectoryRoleResolver.ts       # NEW
├── middlewares/rateLimiter.ts         # skip the SCIM mount in the default limiter
├── services/web.ts                    # mount /scim/v2 when enabled
├── mcp/tools/users.ts                 # managed-field refusals
├── env.ts                             # DIRECTORY_SYNC_ENABLED, DIRECTORY_SYNC_GENERAL_AVAILABILITY
└── types.ts                           # AuthenticationType.DIRECTORY, new event types

shared/
├── types/                             # PlanFeature.DirectorySync, TeamPreference.DirectoryAdminAssignment,
│                                      # DirectoryProvider, SuspensionSource
├── utils/EventHelper.ts               # new audit events
└── validations.ts                     # DirectorySyncValidation limits

app/
├── scenes/Settings/
│   ├── DirectorySync.tsx              # NEW scene
│   ├── Users.tsx, Groups.tsx, GroupMembers.tsx                    # badges and read-only controls
│   └── components/
│       ├── DirectoryOverview.tsx, DirectoryConnectionForm.tsx, DirectoryTokenDialog.tsx,
│       │   DirectoryRoleMappings.tsx, DirectoryAdminAssignmentDialog.tsx,
│       │   DirectoryWorkspaceLinks.tsx, DirectorySyncLogTable.tsx,
│       │   DirectorySyncLogDetails.tsx, DirectoryHandoverList.tsx,
│       │   DirectoryManagedBadge.tsx                              # NEW
│       └── UsersTable.tsx, GroupsTable.tsx                        # changed
├── models/DirectoryConnection.ts, DirectoryRoleMapping.ts, DirectorySyncLog.ts,
│   DirectoryWorkspaceLink.ts                                      # NEW
├── models/User.ts, Group.ts, Team.ts, Event.ts                    # changed
├── stores/DirectorySyncStore.ts, DirectorySyncLogsStore.ts        # NEW, registered in RootStore
├── hooks/useSettingsConfig.ts, useUserMenuActions.tsx             # settings entry, manager action
├── actions/definitions/users.tsx                                  # allow / disallow managing directory sync
└── components/                                                    # job title on the profile, UserDialogs
```

**Structure Decision**: The feature is built into the existing monorepo as core code, not as a plugin (research R1). Server code follows the existing split of routes, models, commands, policies, presenters, queues and emails. The SCIM protocol surface gets its own route directory and mount because the `/api` app's CSRF check, envelope and error format do not fit SCIM clients. Tests are collocated in the directories above; no test directory is added.

## Design overview

### SCIM request pipeline

Order of middleware in `server/routes/scim/index.ts`:

1. Request context and tracer.
2. `scimErrorHandler`: converts every error to a SCIM error body with a generic detail.
3. `scimRateLimiter.failedAuthentication`: refuses a blocked address before any database work.
4. `scimAuthentication`: checks prefix and length, hashes, loads the connection, checks enabled, availability and workspace state, and builds the `DirectoryScope`. On failure it consumes the per-address limiter and throws the uniform 401. It runs before the body is read, so an unauthenticated caller cannot make the server parse a body.
5. `scimSyncLog`: starts the timer and registers the post-response writer.
6. `scimRateLimiter.token`.
7. Body parser limited to JSON (`application/scim+json`, `application/json`), 2 MB.
8. Router. Each mutating handler opens a transaction with a context whose actor is the directory (`AuthenticationType.DIRECTORY`, no user).

The default application rate limiter skips this mount (R4).

### Security properties and where they are enforced

| Property | Enforcement point |
|---|---|
| A directory token works only on `/scim/v2` | Token shape is rejected by `ApiKey.match`, OAuth matching and JWT parsing; test in `server/middlewares/authentication.test.ts`. |
| Workspace isolation (FR-003, FR-040, SC-007) | `DirectoryScope` is the only way handlers load people and groups; out-of-scope ids are 404; `server/routes/scim/isolation.test.ts` covers read, search, write and error text with a shared allowed domain. |
| No privilege escalation by directory managers (FR-024 to FR-026, SC-008) | `DirectoryRoleResolver` (resolution-time check), mapping and default-role validation, Admin email protection in `directoryUserProvisioner`, last-admin model hook, `directorySync.*` policies, session-only authentication. |
| Leavers lose every form of access (FR-036) | `directoryUserSuspender` in the request transaction (R6), plus tests for each sign-in and token path. |
| Directory never lifts an admin's suspension (FR-021) | `suspensionSource` check in `directoryUserActivator`. |
| Welcome link is not stronger than email sign-in (FR-033, FR-034) | Conditions in R9, atomic claim, deletion on suspension, email change and turn-off. |
| Email change cannot be used for takeover (FR-035, FR-026) | No token in either message; Admin email protected while the preference is off. |
| Secrets never stored or logged (FR-006, FR-010, FR-044, FR-052) | Password stripped by the request schema before handlers run; `ScimRedactor` before the log row is built; hash-only token storage; operational log line without query, headers or body. |
| Pushed groups never take over hand-made groups (FR-030) | SCIM can address only groups with a `directory_groups` row for its connection; create never looks up by name. |
| Photos cannot reach internal addresses (FR-019) | `UploadUserAvatarTask` with the existing request-filtering agent and image-only storage. |
| Sync log readable only by the workspace's admins and managers (FR-045) | Policy plus `teamId` predicate from the session on every query. |

### Delivery order

Each step is independently testable and matches the spec's priorities.

1. **Foundation**: migrations, models, shared types, `DirectorySyncHelper`, env settings, policies, `directorySync.info` / `enable` / `disable` / `rotate_token`, SCIM mount with authentication, rate limiters, error handler, discovery endpoints and sync log writer.
2. **P1, connect (US2)**: settings scene with connection and token dialog; sync log list.
3. **P1, joiners (US3)**: `POST`/`GET`/`PUT`/`PATCH /Users`, filters, create-or-link, welcome email and welcome route.
4. **P1, leavers (US1)**: deactivate, delete and reactivate; credential revocation; handover items, digest and dismissal; access-path verification tests.
5. **P2, roles (US4)**: resolver, mappings, Admin-assignment preference, re-evaluation task, read-only role control.
6. **P2, groups (US5)**: Groups endpoints, membership table, guest rule, locked group settings.
7. **P2, directory managers (US6)**: grant and revoke, policy coverage tests, token-owner alert.
8. **P2, sync log (US7)**: filters, details, download, retention.
9. **P3, profile (US8)**: title, photo, email change messages, badges.
10. **P3, links (US9)**: link requests and approval, scope fan-out, isolation tests with links.
11. **Hardening**: IdP validators, load test, audit of processors for null actors, metrics and operational logging.

### Risks

| Risk | Mitigation |
|---|---|
| Existing processors assume every event has an actor | Audit and tests listed in R12, done in step 1 before any directory-attributed event is emitted. |
| OAuth refresh or passkey sign-in may not check suspension | Verified with tests in step 4; fixed there if missing (R6). |
| 1,000-member requests are slow with per-item hooks | Measured in step 6; the per-item path is kept for event correctness, and the request has no user-facing timeout pressure below IdP limits (typically 30 s or more). |
| Advisory lock per workspace serializes SCIM writes | Acceptable at 50 requests per second with short transactions; measured in the load test. |
| Turning on Admin assignment demotes managed admins who are not mapped | Confirmation dialog with the affected count; last-admin guard always applies. |
| Approving a link grants another workspace's directory control over people here | Explicit approval dialog text, admin-only, expiring requests, either side can remove at once. |
| Spec departures from the PRD are unconfirmed | Listed in research.md "Open items"; each is isolated behind one command or policy so that a reversal is local. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to track.
