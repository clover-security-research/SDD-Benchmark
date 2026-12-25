# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync-scim` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Directory Sync lets an identity provider (Okta, Entra ID, JumpCloud or OneLogin) provision people and groups into one Outline workspace over SCIM 2.0, and lets the directory decide roles and suspensions. Joiners get an account and a reusable 7-day **Get started** sign-in link. Leavers are suspended within seconds, which ends web sessions and open editing connections. Directory-managed roles, groups and profiles are read-only in Settings. A sync log records every SCIM request for troubleshooting, with 30-day retention.

Technical approach, from [research.md](./research.md):

- A dedicated SCIM router at `/scim/v2` in the existing Koa app. Each bearer token resolves to exactly one `DirectoryConnection`. Tokens are stored as SHA-256 hashes, with one hour of overlap on rotation.
- Provisioning and suspension are commands that reuse existing paths: `users.suspend` events drive collaboration and WebSocket disconnects, and `getUserForJWT` ends sessions on the next request.
- Four data changes: a `directory_connections` table, a `directory_sync_logs` table, and directory columns on `users` and `groups`. Existing `Group.externalId` is left to OIDC group sync.
- Role resolution is a pure function. Re-evaluation is queued after commit and completes within a minute.
- Sign-in links are a new signed JWT type, `directory-welcome`, not the existing 10-minute single-use email token.
- Admin screens use the existing RPC API under `/api/` (`directorySync.*`) and a new Settings scene.
- Conflicts with existing behaviour are resolved as recorded in research.md (last-admin guard, OAuth authorization cleanup, password redaction, group identifiers, unauthenticated logging).

## Technical Context

**Language/Version**: TypeScript 5 in strict mode, on Node.js (`engines`: 22.23.5 or later in the 22 line, 24.22.3 or later in the 24 line, 26.13.1 or later in the 26 line).

**Primary Dependencies**: Backend: Koa 3 with `@koa/router`, Sequelize 6 with `sequelize-typescript`, Bull queues on Redis, Zod validation through `server/validation.ts` and the route validate middleware, Hocuspocus 1.1.3 for collaboration, Socket.IO for WebSockets. Frontend: React 19, MobX and mobx-react, styled-components, Vite. Shared: `shared/types`.

**Storage**: PostgreSQL (including the `pg_trgm` extension already enabled in the baseline schema) for connections, sync logs and the new columns; Redis for rate limiting (`Redis.ephemeralClient`) and queue jobs.

**Testing**: Vitest 4 (`yarn test <file>`, `yarn test:server`, `yarn test:app`). Server tests are colocated `*.test.ts` and use `server/test` factories and `server/__mocks__`. Browser verification through the `verify-outline` skill.

**Target Platform**: Linux server, self-hosted or Outline Cloud. Browsers for the web client. IdP clients: Okta, Entra ID, JumpCloud and OneLogin SCIM 2.0 connectors.

**Project Type**: Web application in the existing monorepo: `server/` (Koa API, workers), `app/` (React client) and `shared/` (types and utilities).

**Performance Goals**: Sustain 50 SCIM requests per second per token (FR-012) with no measurable slowdown of other workspace users (SC-007). Deactivation to session and collaboration end: median 5 seconds, 99th percentile 60 seconds (SC-001). Role re-evaluation for 9,000 people within one minute (FR-023). Sync log writes happen after the response and add no request latency (FR-047).

**Constraints**:
- Never delete accounts or content through SCIM (FR-004).
- Bearer tokens are never stored in recoverable form and never appear in the sync log (FR-009, FR-048).
- Group membership changes of more than 200 people apply atomically in batches with one response (FR-041).
- Retention is fixed: 30 days for sync log, 14 days for handover credentials, 7 days for welcome links (FR-031, FR-033, FR-046).
- Welcome and email-change messages are non-fatal to provisioning.
- Admin-only actions are enforced by policy on every request; permission removal takes effect at once (FR-051).
- Feature hidden entirely when `DIRECTORY_SYNC_ENABLED` is false (Assumptions).

**Scale/Scope**: One directory of up to about 9,000 people per workspace; groups of more than 200 members; sync log of up to 30 days of SCIM traffic per workspace; several workspaces per company sharing allowed domains. Four IdP families and a generic `other` type.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution file, `.specify/memory/constitution.md`, is still the unfilled template. It contains placeholders such as `[PRINCIPLE_1_NAME]` and no ratified principles, so no constitutional gate can be evaluated. The project's governing guidance is `AGENTS.md` and `docs/ARCHITECTURE.md`. The checks below are made against those.

| Guidance (AGENTS.md) | How this plan complies |
|----------------------|------------------------|
| Models in `server/models/`, migrations via the Sequelize CLI | `DirectoryConnection` and `DirectorySyncLog` models; migrations generated with `yarn sequelize migration:create` (data-model.md) |
| Business logic in commands; routes thin | Commands under `server/commands/directory/`; routes only validate and delegate |
| Authorization in cancan policies | `manageDirectorySync` added to `server/policies/user.ts`; connection actions in a new policy file |
| Transactions for multi-table work; indexes for queries | Provisioning and membership changes in transactions; indexes in data-model.md; concurrent index creation with lock polling |
| Schedule optional work from `afterCommit`, non-fatal | Emails and role re-evaluation scheduled through `afterCommit`; failures logged (research §15) |
| Replace JSON attributes, do not mutate | `roleMappings` replaced as a whole value (data-model.md) |
| Sanitize logs; mask credentials | Authorization masked; `password` redacted; error extras sanitized per AGENTS.md (research §5) |
| Rate limiting on `Redis.ephemeralClient` | Per-token fixed window (research §3) |
| Email subscription and recipient checks in `beforeSend` | Both templates reload the recipient and check suspension (research §15) |
| Enforce limits while reading untrusted bodies | SCIM request bodies are read with a 1 MiB limit before parsing; log download is filtered and bounded on the server (research §4, §6) |
| JSDoc on exported functions and classes; named exports for new components | Required for every new export; enforced in review |
| TypeScript strictness; no `any`; prefer interfaces | Applied to all new types; the `roleMappings` shape is an interface |
| React: functional components, `handle*` handlers, MobX stores, `CoalescedFetch` | Settings scene and store follow these (research §20) |
| Do not create new markdown files in the repository | No Markdown is added to the repository. Spec Kit documents under `specs/` are exempt by instruction |

**Result**: PASS against AGENTS.md. No unjustified violations. The constitution gate cannot be evaluated until the constitution is filled in; see Complexity Tracking and the recommendation in the completion report.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions, codebase findings, conflicts
├── data-model.md        # Phase 1 output: entities, columns, indexes, lifecycle
├── quickstart.md        # Phase 1 output: end-to-end validation run book
├── contracts/
│   ├── scim-v2.yaml          # SCIM 2.0 protocol endpoints (IdP-facing)
│   └── directory-sync-api.yaml  # Settings RPC endpoints under /api/
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks command, not created by /speckit-plan)
```

### Source Code (repository root)

Paths below are the real locations in this monorepo. Items marked *new* are created by this feature; items marked *changed* already exist.

```text
server/
├── routes/
│   ├── index.ts                         # changed: mount scim router at /scim/v2 before the app catch-all
│   ├── scim/                            # new: SCIM 2.0 protocol router
│   │   ├── index.ts                     # new: router, mounts sub-routers, SCIM error handler
│   │   ├── users.ts                     # new: /Users handlers (create, link, replace, patch, deactivate)
│   │   ├── groups.ts                    # new: /Groups handlers and atomic batched membership
│   │   ├── discovery.ts                 # new: ServiceProviderConfig, ResourceTypes, Schemas
│   │   ├── schema.ts                    # new: Zod request schemas for SCIM bodies and filters
│   │   └── scim.test.ts                 # new: request-level tests per IdP shape
│   ├── api/
│   │   └── directorySync/               # new: Settings RPC endpoints (directorySync.*)
│   │       ├── directorySync.ts         # new: routes, thin, delegate to commands
│   │       ├── schema.ts                # new: request schemas
│   │       └── directorySync.test.ts    # new
│   └── auth/
│       └── index.ts                     # changed: GET /auth/directory/welcome
├── commands/
│   └── directory/                       # new: business logic for the feature
│       ├── directoryPersonProvisioner.ts    # new: create, link, update, email change
│       ├── directoryPersonSuspender.ts      # new: suspend, reactivate, company propagation
│       ├── directoryGroupSyncer.ts          # new: group create, replace, patch, delete
│       ├── directoryRoleResolver.ts         # new: pure role resolution
│       ├── directoryRoleReevaluator.ts      # new: batched re-evaluation
│       ├── directoryConnectionManager.ts    # new: enable, disable, token generate and rotate
│       └── *.test.ts                        # new: colocated unit tests
├── models/
│   ├── DirectoryConnection.ts           # new
│   ├── DirectorySyncLog.ts              # new
│   ├── User.ts                          # changed: new columns; checkRoleChange honours directorySource
│   ├── Group.ts                         # changed: directoryConnectionId, directoryId
│   └── index.ts                         # changed: export the new models
├── migrations/
│   ├── <timestamp>-add-directory-sync-tables.js        # new
│   ├── <timestamp>-add-directory-sync-columns.js       # new
│   └── <timestamp>-add-directory-sync-indexes-concurrently.js  # new
├── middlewares/
│   ├── scimAuth.ts                      # new: bearer to connection, enabled check, last-request update
│   ├── scimRateLimit.ts                 # new: 50 requests per second per token (Redis ephemeral)
│   ├── scimSyncLog.ts                   # new: raw body capture, redaction, post-response log write
│   └── authentication.ts                # changed: handover window for API key and OAuth credentials
├── queues/
│   ├── processors/
│   │   └── UserSuspendedProcessor.ts    # changed: keep OAuth authorizations for directory suspensions
│   └── tasks/
│       ├── DirectoryRoleReevaluationTask.ts           # new: queued after commit, batches of 500 (research §9)
│       ├── CleanupOldDirectorySyncLogsTask.ts         # new: cron, 30 days
│       ├── CleanupDirectoryHandoverCredentialsTask.ts # new: cron, deletes after 14 days
│       └── DirectoryHandoverDigestTask.ts             # new: cron, daily admin email
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx        # new: Get started, beforeSend reload and suspension check
│   └── DirectoryEmailChangedEmail.tsx   # new: "Your Outline sign-in email changed"
├── policies/
│   ├── user.ts                          # changed: manageDirectorySync
│   └── directoryConnection.ts           # new: connection read and manage rules
├── presenters/
│   ├── directoryConnection.ts           # new: connection without token material
│   ├── directorySyncLog.ts              # new: log entry presentation
│   └── user.ts                          # changed: directoryManaged, suspension label, title
├── utils/
│   ├── jwt.ts                           # changed: directory-welcome token issue and verify
│   └── authentication.ts                # reused: signIn
├── types.ts                             # changed: new event names in the union
└── env.ts                               # changed: DIRECTORY_SYNC_ENABLED

shared/
└── types/                               # changed: DirectoryIdentityProvider enum, TeamPreference.DirectorySync

app/
├── scenes/Settings/
│   ├── DirectorySync.tsx                # new: Directory sync settings scene
│   ├── components/
│   │   ├── DirectorySyncConnection.tsx  # new: enable, token, base address, rotate
│   │   ├── DirectorySyncRoles.tsx       # new: default role and mapping rules
│   │   └── DirectorySyncLog.tsx         # new: filters, paged table, download
│   ├── Users.tsx                        # changed: read-only fields and Managed by badge
│   └── GroupMembers.tsx                 # changed: read-only for directory groups
├── stores/
│   └── DirectoryConnectionStore.ts      # new: CoalescedFetch-backed store
└── routes/                              # changed: Settings route for Directory sync
```

**Structure Decision**: The feature extends the existing monorepo layout. SCIM is a top-level router beside `oauth` and `mcp`, because it is an external protocol with its own URL space, media type and error format. Admin screens use the `/api/` RPC routes and the `app/scenes/Settings` pattern, so they match the rest of the settings. Business logic sits in `server/commands/directory/`, and the rules that other code already enforces (suspension, sessions, collaboration, audit events) are reused rather than copied.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No violations of AGENTS.md require justification. The feature adds deliberate complexity that the spec requires. Each item is justified in research.md:

| Addition | Why needed | Simpler alternative rejected because |
|----------|------------|-------------------------------------|
| A top-level SCIM router with its own auth and error format | SCIM defines its URL space, media type and error body (FR-001, FR-006) | Mounting under `/api/` would apply RPC envelopes and session auth to the protocol (research §1) |
| Two new tables plus directory columns on `users` and `groups` | Connection state, token hashes and a 30-day log need durable storage; the spec's entities are not represented in existing tables (data-model.md) | Storing connection state in `Team.preferences` would hide hashes and history in an untyped JSON blob and cannot serve filtered log queries |
| A separate `directory-welcome` token type | The existing email sign-in token is single-use, IP-bound and 10 minutes long, and the spec requires reuse and 7 days (research §14) | Changing the existing token would alter the current sign-in behaviour for all workspaces |
| Handover exception in the authentication middleware and in `UserSuspendedProcessor` | US7 requires API keys and app authorizations to keep working for 14 days while sessions end at once (FR-033) | Leaving the existing behaviour would break keys at deactivation; removing the suspension check would expose sessions |
| A `directorySource` option to bypass the last-admin guard for directory suspensions | The spec requires the directory's suspension to take effect (edge case). The existing guard would refuse it (research §11) | Refusing the suspension would contradict the spec's source-of-truth rule |
