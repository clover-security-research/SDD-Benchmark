# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

## Summary

Add a SCIM 2.0 service at `/scim/v2` so that a company's IdP can create, update and suspend people, push groups and decide roles. Add a settings area where admins and allowed Members run the connection.

SCIM is a separate Koa app with its own authentication, body limit, rate limit and error format. Requests go through commands that write to the existing `User` and `Group` models in one transaction and emit the usual events, so existing processors revoke access. Changes to other workspaces go through a transactional outbox. Each request is redacted and logged after its response. The reasoning is in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js 22, 24 or 26 as in `engines`

**Primary Dependencies**: Koa, `@koa/router`, zod, Sequelize, Bull, `rate-limiter-flexible`; React, MobX, styled-components. No new dependencies

**Storage**: PostgreSQL (8 new tables, 4 changed) and Redis (rate limits, one-time codes, queues)

**Testing**: Vitest with collocated `.test.ts` files, `server/test/factories.ts` and `TestServer`; `verify-outline` for browser checks

**Target Platform**: Linux server, cloud and self-hosted; responsive web client

**Project Type**: Web application in the existing monorepo (`app/`, `server/`, `shared/`)

**Performance Goals**: 50 requests per second per token; deactivation within 5 s at the median and 60 s at the 99th percentile; role changes for 9,000 people within 60 s; log entries visible within 1 s

**Constraints**: 1 MB bodies; group changes with 1,000 members are atomic; no credential in logs, events or queues; safe to deploy beside the previous release

**Scale/Scope**: Directories up to 9,000 people, about 9.7 million log rows per month for such a customer; 8 user stories, 58 requirements, about 25 new RPC routes and 4 new screens

No unknowns remain; each was resolved in [research.md](./research.md).

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

`.specify/memory/constitution.md` is the unfilled template and defines no principles. The rules in `AGENTS.md` are used as gates.

| Gate                                                                             | Before research | After design                                                          |
| -------------------------------------------------------------------------------- | :-------------: | --------------------------------------------------------------------- |
| Reuse the existing structure, no new dependencies                                |      Pass       | Pass. Core routes, commands, models, tasks and policies               |
| Thin routes, logic in commands and models                                        |      Pass       | Pass. SCIM and RPC routes only parse, authorize and present           |
| Permissions checked on the server; sensitive routes use `AuthenticationType.APP` |      Pass       | Pass. All settings routes                                             |
| Transactions for multi-table writes; optional work after commit                  |      Pass       | Pass. Emails and photos use `afterCommit` and cannot fail the request |
| Right row-lock level, tested with concurrent transactions                        |      Pass       | Pass. Lock order in research R4                                       |
| Exact, case-insensitive email matching within a workspace                        |      Pass       | Pass. Research R5                                                     |
| Limits enforced while reading untrusted input                                    |      Pass       | Pass. Body reader counts bytes as they arrive                         |
| One-time secrets consumed atomically                                             |      Pass       | Pass. Welcome links and codes                                         |
| `Redis.ephemeralClient` for rate limits                                          |      Pass       | Pass                                                                  |
| No secrets in plain text, logs or errors                                         |      Pass       | Pass. Hashes, derived welcome tokens, dedicated redaction             |
| Emails recheck the recipient in `beforeSend`                                     |      Pass       | Pass. All new templates                                               |
| No new Markdown files                                                            |      Pass       | Pass. Only Spec Kit documents, which the task exempts                 |
| JSDoc, no `any`, collocated tests, no manual translations                        |      Pass       | Enforced in implementation                                            |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── scim-api.md
│   └── settings-api.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

New files, unless marked _(change)_:

```text
shared/
├── types/plans.ts                     (change) PlanFeature.DirectorySync
├── types/auth.ts                      (change) AuthenticationType.SCIM, DirectoryProvider
└── utils/EventHelper.ts               (change) new audit events

server/
├── env.ts                             (change) SCIM_ENABLED; also .env.sample
├── main.ts                            (change) default rate limiter skips /scim
├── services/web.ts                    (change) mount /scim
├── context.ts, types.ts               (change) teamId and connection in the auth context
├── migrations/                        see data-model.md
├── models/
│   ├── DirectoryConnection.ts, DirectoryRoleMapping.ts, DirectoryLink.ts,
│   │   DirectoryLinkOperation.ts, DirectorySyncLog.ts, DirectoryHandoverItem.ts,
│   │   ExternalGroupMember.ts, WelcomeLink.ts
│   ├── User.ts                        (change) columns, managed-field and manager hooks, email claim
│   ├── Group.ts, GroupUser.ts, ExternalGroup.ts, Event.ts, Team.ts   (change)
│   └── base/Model.ts                  (change) workspace and actor for SCIM events
├── policies/directorySync.ts          plus user.ts, group.ts (change)
├── presenters/                        directory presenters; user, event, externalGroup (change)
├── commands/
│   ├── directoryUserWriter.ts         create, match, replace, patch
│   ├── directoryUserSuspender.ts      suspend and reactivate
│   ├── directoryGroupWriter.ts        groups and members
│   ├── directoryRoleUpdater.ts        apply evaluateDirectoryRole
│   ├── directoryLinkApplier.ts        outbox
│   ├── welcomeLinkCreator.ts
│   └── userProvisioner.ts, userInviter.ts, teamPermanentDeleter.ts   (change)
├── routes/
│   ├── scim/                          index, users, groups, discovery, schema
│   │   └── middlewares/               authentication, body, errors, rateLimiter, syncLog
│   ├── api/                           directorySync, directoryRoleMappings, directorySyncLogs,
│   │                                  directoryLinks, directoryHandover, welcomeLinks;
│   │                                  users, groups, events (change)
│   └── auth/                          welcome.ts; index.ts (change)
├── emails/templates/                  DirectoryWelcomeEmail, DirectoryEmailChangedEmail,
│                                      DirectoryEmailChangedNoticeEmail, WelcomeCodeEmail,
│                                      DirectoryHandoverEmail, HandoverAssignedEmail,
│                                      DirectoryLinkFailureEmail
├── queues/
│   ├── tasks/                         see Background work
│   └── processors/UserCreatedProcessor.ts   (change) no second welcome email
├── storage/LockHelper.ts              (change) acquireShared
├── logging/Metrics.ts                 (change) distribution
└── utils/
    ├── scim/                          filter, path, patch, normalize, redact, searchTerms, errors
    ├── evaluateDirectoryRole.ts
    ├── authentication.ts, jwt.ts      (change)
    └── VerificationCode.ts            (change) purpose, atomic consume

app/
├── models/, stores/                   directory models and stores; User, Group, RootStore (change)
├── routes/index.tsx                   (change) /welcome
├── hooks/useSettingsConfig.ts         (change)
└── scenes/
    ├── Welcome.tsx
    └── Settings/                      DirectorySync/ (one file per tab), Handover.tsx;
                                       Authentication, Users, Profile (change)

plugins/webhooks/server/tasks/DeliverWebhookTask.ts   (change) ignore directory* events
```

**Structure Decision**: Core code in the existing `app`, `server` and `shared` folders. A plugin is not suitable (research R1).

## Design Overview

### A SCIM write

1. Authenticate by token hash; the connection fixes the workspace.
2. Parse and normalize the body into one desired state.
3. Open a transaction, take the shared directory lock, and re-read the connection and links.
4. Resolve the person or group inside the allowed workspaces; anything else is 404.
5. Take the remaining locks in the order in research R4, check rules, write only differences, and evaluate roles.
6. Write outbox rows for linked workspaces, commit, then apply them.
7. Schedule emails and photo download; respond with state read after step 6; log.

Deadlock and serialization errors are retried once from step 3.

### Background work

| Task                               | Trigger                                        | Purpose                                                            |
| ---------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------ |
| `EvaluateDirectoryRolesTask`       | Mapping, default role or admin-control change  | Find differences, schedule chunks (High priority)                  |
| `EvaluateDirectoryRolesChunkTask`  | Above                                          | Update up to 250 people                                            |
| `ApplyDirectoryLinkOperationsTask` | Failed or timed-out inline apply; hourly sweep | Retry the outbox                                                   |
| `DirectoryHandoverEmailTask`       | Daily                                          | One email per workspace admin                                      |
| `CleanupDirectorySyncDataTask`     | Daily, partitioned, repeats until done         | Logs over 30 days; finished operations and expired links and items |

### Observability

Metrics: `scim.request` (status, provider, resource, `reused`), `scim.duration`, `scim.suspend_latency` (request start to commit, and to connection close), `scim.log_write_failed`, `scim.link_operation`. One `Logger.info` line per request with method, route path, status, duration and workspace only. The path has IDs but never the query string.

## Delivery Order

Each phase can be tested alone and is hidden by `TeamFlag.DirectorySync` in the cloud. **Phases 1 and 2 must ship before any design partner connects.** Self-hosted installs have no flag, so `SCIM_ENABLED` defaults to `false` until phase 6 is complete, and then to `true` as FR-001 requires.

| Phase | Content                                                                         | Stories          |
| ----- | ------------------------------------------------------------------------------- | ---------------- |
| 0     | Migrations, models, event attribution, locks, availability, policies            |                  |
| 1     | SCIM app, tokens, discovery, users, connection screen, redaction and log writer | 1, 2 (accounts)  |
| 2     | Suspension, reactivation, managed fields, last-admin rule                       | 3                |
| 3     | Welcome links, email changes, SSO linking                                       | 2 (sign-in)      |
| 4     | Groups, mappings, admin control                                                 | 4                |
| 5     | Directory managers; log and overview screens                                    | 5, 6             |
| 6     | Workspace links; handover                                                       | 7, 8             |
| 7     | Load tests, IdP suites, security test                                           | Success criteria |

Admin-rights protection (FR-030) belongs to phase 1, not phase 4: from the first token on, SCIM must be unable to grant Admin or change an Admin's email.

## Risks

| Risk                                            | Mitigation                                                                              |
| ----------------------------------------------- | --------------------------------------------------------------------------------------- |
| Sync log growth in Postgres                     | Page cap, batch cleanup, load test with 10 million rows; partitioning as the fallback   |
| A screen or API path still edits managed fields | Model hook rather than route checks alone; test every existing route                    |
| Escalation by directory managers                | Dedicated tests for each refusal in SC-008                                              |
| Links leak data between workspaces              | One resolver for all lookups; tests with an unlinked third workspace                    |
| 1,000-member change exceeds IdP timeouts        | Set-based difference and role queries; timed test                                       |
| Null actors break code that expects a person    | Review `event.actorId` and `createdBy` users in processors and presenters; see F2 to F4 |
| Spec departures are not yet confirmed           | Largest effect on phases 3 and 6, which come late                                       |

## Complexity Tracking

No gate is violated. The parts that go beyond the simplest design are recorded for reviewers:

| Addition                                      | Why needed                                                  | Simpler alternative rejected because                            |
| --------------------------------------------- | ----------------------------------------------------------- | --------------------------------------------------------------- |
| `external_group_members` beside `group_users` | Guests cannot be in groups but their role may come from one | The role would switch back and forth on every sync              |
| Outbox for linked workspaces                  | A change must survive a crash and a failure elsewhere       | One transaction would undo everything; a plain task can be lost |
| Separate redaction function                   | The log must keep all non-secret data                       | `sanitize()` truncates nested data and drops `content`          |
