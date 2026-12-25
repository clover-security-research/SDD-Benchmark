# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync-scim` (spec directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

## Summary

Add a SCIM 2.0 server to Outline so an IdP (Okta, Microsoft Entra ID, JumpCloud, OneLogin) can provision, update, suspend and reactivate people, and push groups, for one workspace. The workspace admin turns Directory Sync on, which creates a directory connection with a bearer token and a default role. Directory managers (a new per-member grant) run the connection, edit role mapping and read the sync log.

Technical approach, grounded in the existing code:

- **SCIM endpoints** are a new Koa router mounted at `/api/scim/v2` on the root router, before the `api` middleware stack. The stack wraps bodies in `{ data }` and applies CSRF, so SCIM bypasses it and uses its own bearer authentication and SCIM error format.
- **People and groups** are created and updated through the existing command layer: a `directoryUserProvisioner` that reuses the email-matching rules of `userProvisioner`, and a `directoryGroupSyncer` that reuses `Group` and `GroupUser` with the `Group.createWithCtx` / `GroupUser.findOrCreateWithCtx` pattern.
- **Suspension** reuses the `users.suspend` event, so `CollaborationAuthorizationProcessor` already ends live connections, and `getUserForJWT` refuses web sessions. Suspension also rotates `jwtSecret`, which ends sessions and revokes welcome links at once.
- **Handover window** needs targeted changes. Today suspension destroys `OAuthAuthentication` rows and API-key auth refuses any suspended user. Both get a carve-out for directory suspensions inside 14 days.
- **Welcome link** is a 7-day, multi-use JWT (`type: "directory-welcome"`) signed with the user's `jwtSecret`, accepted by a new sign-in route.
- **Sync log, token storage and retention** follow the existing Sequelize model, Redis ephemeral client and cleanup-task patterns.
- **Admin UI** lives under `app/scenes/Settings/` with a new "Directory sync" settings page, plus read-only "Managed by" states in the existing member and group screens.

All decisions and the reasons for each are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js (version pinned by the repo's `package.json` engines)

**Primary Dependencies**: Koa and `@koa/router` (server routing), Sequelize and sequelize-typescript (ORM), Bull on Redis (queues and cron tasks), MobX and React with styled-components (UI), `jsonwebtoken` via `server/utils/jwt.ts` (welcome links and sessions), existing `@server/emails` React email templates, Zod-based validation (`server/middlewares/validate.ts`)

**Storage**: PostgreSQL (new tables `directory_connections`, `directory_role_mappings`, `directory_sync_logs`; new nullable columns on `users` and `groups`; one functional index on `users`), Redis (`Redis.ephemeralClient` for the per-token rate limit and request-path caches)

**Testing**: Vitest (`yarn test:server`, `yarn test:app`, `yarn test:shared`), colocated `*.test.ts` files, `server/test` helpers and factories, mocks in `server/__mocks__`

**Target Platform**: Linux server (Node.js API and background workers) on cloud and self-hosted; web client on desktop and mobile browsers

**Project Type**: Web application (monorepo with `server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: SC-001 median deprovisioning under 5 s, p99 under 60 s; SC-002 sessions, live editing and sign-in ended within 60 s; SC-006 a 9,000-person directory on a 40-minute cycle produces no rate-limit failures. Rate limit of 50 SCIM requests per second per token (FR-006). Group membership changes of up to 1,000 members in one request, applied atomically (edge case).

**Constraints**: The IdP must not be required for people to use Outline (edge case). Tokens are stored only in protected form (hash), never in plain text. Sync-log entries are kept 30 days and are readable only by admins and directory managers. No password is ever stored, and a `password` attribute is accepted and ignored. Email matching is case-insensitive within the workspace. Every SCIM error uses the SCIM error schema.

**Scale/Scope**: One directory connection per workspace. Company workspaces are the workspaces that share an allowed domain. Design load is the SC-006 scenario: 9,000 people per workspace, each checked by the IdP on a 40-minute cycle.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gates apply. The de facto rules are the repository's `AGENTS.md` conventions, and this plan follows them:

| Area | Rule (AGENTS.md) | How the plan complies | Status |
|------|------------------|-----------------------|--------|
| Layout | Models in `server/models/`, commands for multi-model logic, thin routes, presenters for responses | Models, `server/commands/directory*`, `server/routes/scim/`, `server/presenters/directory*` | PASS |
| Migrations | Generate with Sequelize CLI; `CREATE INDEX CONCURRENTLY` for indexes on live tables | Migration list in data-model.md | PASS |
| Transactions | Use transactions for multi-table operations | Each SCIM mutation runs in one transaction; cross-workspace changes stay in one transaction per request | PASS |
| Secrets | Never store secrets in plain text; env vars for secrets | Tokens stored as hashes; sync-log `Authorization` redacted | PASS (see research R2, R13) |
| Authz | Policies in `server/policies/`, cancan checks | New `directorySync` policy; group and user policies refuse changes to directory-managed records | PASS |
| Rate limiting | `Redis.ephemeralClient` for rate limits | Per-token fixed window in Redis | PASS |
| Email | Subscription and suppression checks in `beforeSend` | Welcome and email-change templates use the workspace's sender; no subscription setting added (spec assumption) | PASS |
| Migrations under concurrency | Advisory locks polled with `LockHelper.tryAcquire` | Not applicable to the proposed migrations; the functional index uses `CONCURRENTLY` outside a transaction | PASS |
| Error handling | Custom error classes in `server/errors.ts`; SCIM error format | New `DirectorySyncError` helpers plus SCIM error serializer | PASS |
| Docs | JSDoc on exported functions, no new `.md` files outside spec artifacts | JSDoc on all new exports; artifacts here are Spec Kit documents, which the user exempted from the rule | PASS |
| Tests | Colocated tests, `vi.mock` tests start with `// @vitest-isolate true` | Test plan in quickstart.md | PASS |

**Gate result**: PASS, with no unjustified violations. Complexity Tracking below records the new tables and the carve-outs, which are required by the spec.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions and rationale
├── data-model.md        # Phase 1 output: entities, fields, state transitions
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   ├── scim-v2.md       # SCIM endpoints served by Outline
│   └── directory-api.md # Admin RPC endpoints, sync-log download, welcome link
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
server/
├── routes/
│   ├── scim/                          # NEW: SCIM 2.0 router mounted at /api/scim/v2 (bearer auth, SCIM errors)
│   │   ├── index.ts                   # Router composition, content type, error handler
│   │   ├── users.ts                   # /Users read, list, create, replace, patch, delete
│   │   ├── groups.ts                  # /Groups read, list, create, replace, patch, delete
│   │   ├── discovery.ts               # ServiceProviderConfig, ResourceTypes, Schemas
│   │   └── schema.ts                  # Zod request schemas, filter parser
│   ├── api/directory/                 # NEW: admin RPC endpoints (directory.*)
│   │   ├── directory.ts
│   │   └── schema.ts
│   └── index.ts                       # Mount SCIM router before the api middleware stack
├── commands/
│   ├── directoryUserProvisioner.ts    # NEW: create/link/update/suspend/reactivate a directory-managed user
│   ├── directoryGroupSyncer.ts        # NEW: create/rename/replace-members of directory groups
│   ├── directoryRoleResolver.ts       # NEW: explicit role > highest mapped role > default role
│   ├── directoryCompanyWorkspaces.ts  # NEW: company workspaces via shared allowed domains
│   └── directoryConnectionCreator.ts  # NEW: create connection, token issue, turn-off revoke
├── models/
│   ├── DirectoryConnection.ts         # NEW
│   ├── DirectoryRoleMapping.ts        # NEW
│   ├── DirectorySyncLog.ts            # NEW
│   ├── User.ts                        # + directoryConnectionId, directoryExternalId, directoryManager flag via UserFlag
│   └── Group.ts                       # + directoryConnectionId, directoryExternalId
├── models/helpers/
│   └── DirectoryTokenHelper.ts        # NEW: token generation, hashing, match (mirrors ApiKey)
├── policies/
│   ├── directorySync.ts               # NEW: admin and directory-manager abilities
│   ├── user.ts                        # Refuse role/name/email edits for directory-managed users
│   └── group.ts                       # Refuse rename and membership edits for directory groups
├── middlewares/
│   ├── scimAuthentication.ts          # NEW: bearer token to connection and team, rate limit
│   ├── authentication.ts              # Handover carve-out for API keys and OAuth bearer tokens
│   └── rateLimiter.ts                 # Reused helpers only
├── utils/
│   ├── jwt.ts                         # + directory-welcome token type, sign and verify helpers
│   ├── directoryFeature.ts            # NEW: availability by deployment (self-hosted vs cloud)
│   └── directoryPublicDomains.ts      # NEW: list of generic email domains excluded from matching
├── queues/
│   ├── processors/
│   │   ├── UserSuspendedProcessor.ts  # Keep OAuth authorizations for directory suspensions in window
│   │   ├── UserCreatedProcessor.ts    # Skip WelcomeEmail for directory-created users
│   │   └── UserUpdatedProcessor.ts    # Skip EmailUpdatedEmail for directory-managed users
│   └── tasks/
│       ├── DirectoryHandoverDigestTask.ts    # NEW: daily admin digest with Reassign actions
│       ├── CleanupOldDirectorySyncLogsTask.ts # NEW: 30-day retention
│       └── DirectoryRoleReevaluationTask.ts   # NEW: re-evaluate roles within one minute of mapping change
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx      # NEW: "Get started" button
│   ├── DirectoryEmailChangedEmail.tsx # NEW: heading "Your Outline sign-in email changed"
│   └── DirectoryHandoverDigestEmail.tsx # NEW
├── migrations/                        # NEW migrations (see data-model.md)
├── presenters/
│   ├── directoryConnection.ts         # NEW
│   ├── directorySyncLog.ts            # NEW
│   └── user.ts                        # + "Managed by" and "Suspended by <IdP>" labels
└── test/                              # factories for connections, tokens, directory users

shared/
├── types/
│   └── directory.ts                   # NEW: DirectoryRole mapping DTOs, log filter types
└── validations.ts                     # + directory name, token and mapping limits

app/
├── scenes/Settings/
│   ├── Directory.tsx                  # NEW: connection, token, default role, role mapping, overview
│   ├── DirectoryLog.tsx               # NEW: sync log with filters and download
│   └── Users.tsx                      # Read-only "Managed by" state for directory-managed people
├── scenes/Settings/components/        # NEW: DirectoryTokenDialog, RoleMappingTable
├── stores/DirectoryConnectionsStore.ts # NEW: MobX store, KeyedCoalescedFetch for fetch deduplication
└── models/DirectoryConnection.ts      # NEW: MobX model

plugins/
└── (no change: SCIM is core, not a plugin, so it is available on self-hosted without configuration)
```

**Structure Decision**: Web application, the existing monorepo layout. SCIM is core code, not a plugin, because FR-048 requires it to be available on self-hosted installations without extra configuration. Availability and the operator switch live in `server/utils/directoryFeature.ts`, which is the single place that decides whether the feature is shown and served (FR-049).

## Complexity Tracking

> Constitution has no principles, so there are no constitution violations. The items below are added complexity the spec requires, with the simpler alternatives rejected.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three new tables (`directory_connections`, `directory_role_mappings`, `directory_sync_logs`) | Token hash with a rotation window, a mapping rule per IdP group, and a 30-day filterable log are separate lifecycles | Storing everything in `Team.preferences` JSON cannot index the log by email or external id, cannot enforce one connection per workspace, and would store the token with the team's settings |
| Carve-out in API-key and OAuth auth for directory-suspended users | FR-029 and FR-031 require keys and app authorizations to keep working for 14 days after deactivation, while every other suspended user is refused | Changing suspension globally would alter behavior for non-directory users, which FR-028 forbids |
| Skipping `UserSuspendedProcessor`'s OAuth destroy for directory suspensions | Same 14-day rule as above; the current processor would delete the authorizations at once | None; the processor must branch on the suspension source |
| Rotating `jwtSecret` on directory suspension | Ends web sessions within the 60 s target and revokes 7-day welcome links, which resolves the open risk in spec Assumptions | Relying only on the suspended-user check leaves a valid welcome link in the JWT payload; rotation is one column write |
| Functional index on `lower(email)` per workspace | Case-insensitive matching (FR-008) cannot use the existing plain `users_email` index | Scanning by lower-cased comparison on a 9,000-person directory on every request would cost one full-table pass per provisioning call |
