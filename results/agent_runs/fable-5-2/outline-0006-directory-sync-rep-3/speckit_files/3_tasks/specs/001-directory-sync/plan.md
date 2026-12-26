# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a workspace's identity provider create, update, deactivate and group people in Outline through SCIM 2.0, with a token-authenticated provisioning address, role mapping, a redacted 30-day sync log and a delegable "directory manager" permission.

Technical approach (details in [research.md](./research.md)):

- A separate Koa application mounted at `/scim/v2` (like `/mcp`) with its own bearer-token authentication, SCIM error format, JSON size limit and rate limits. The token's connection is the only source of the workspace, and every query carries that `teamId`.
- Provisioning logic in commands (`directoryUserProvisioner`, `directoryUserSuspender`, `directoryGroupSyncer`) that reuse the existing `User` and `Group` models, hooks, events and processors. Deactivation suspends, rotates the session secret and removes API keys and connected-app authorizations in one transaction.
- New tables for the connection, role mappings, IdP-pushed group membership and the sync log. New columns on `users` and `groups`.
- RPC management routes under `/api/directorySync.*`, limited to interactive sessions, guarded by two new team abilities.
- A Directory sync settings scene, and read-only treatment of managed people and groups in the existing member and group screens.
- No new runtime dependency.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24/26 as pinned in `package.json`, for both server and client

**Primary Dependencies**: Koa 3 with `@koa/router`, `koa-body`, `koa-mount`; Sequelize 6 with `sequelize-typescript`; zod 4; `rate-limiter-flexible`; Bull queues; React 19, MobX 6, styled-components. No new dependency is added

**Storage**: PostgreSQL (four new tables, new columns on `users` and `groups`); Redis ephemeral client for rate limits only

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `.test.ts` files, shared helpers in `server/test/`

**Target Platform**: Linux server (cloud and self-hosted), responsive web client

**Project Type**: Web application in a monorepo (`server/`, `app/`, `shared/`)

**Performance Goals**: Deactivation effective in under 5 s median and 60 s at the 99th percentile (SC-001); 50 requests per second per token; 1,000-member group change completed within one request; role mapping changes applied to every managed person within 1 minute (SC-008); log entry visible within 1 s of the answer

**Constraints**: Strict workspace isolation with zero cross-workspace results (SC-005); no credential value in any stored or downloaded log entry (SC-006); 1 MB request bodies enforced while reading; log retention 30 days; sync-log writing must not delay the answer; management actions unavailable to API keys and connected apps

**Scale/Scope**: Directories of 9,000 people checked every 40 minutes (SC-004); four IdPs; about 12 SCIM routes, about 15 management routes, 4 new models, 5 email templates, 3 queue tasks, 1 new settings scene with four tabs plus changes to the member and group screens

No item is left as NEEDS CLARIFICATION. All open points were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it contains placeholders and no ratified principles. There are therefore no constitutional gates to evaluate. Recorded decision: the binding project rules in `AGENTS.md` are used as the gates for this plan, and the constitution itself is left untouched because creating it is a separate Spec Kit step.

| Gate (from `AGENTS.md`) | How the design meets it | Status |
|-------------------------|-------------------------|--------|
| Use the repository's structure: models in `server/models/`, policies in `server/policies/`, presenters, thin routes, commands for multi-model logic | See Project Structure. Routes validate, authorize and call commands | PASS |
| Validate request data with schemas; consistent errors; never expose sensitive information | zod schemas for every SCIM and management route; one SCIM error serializer; uniform `401` and `404`; token and hashes never presented | PASS |
| Verify permissions before data access; account-credential routes are `AuthenticationType.APP` | Two new abilities; all management routes require an interactive session; `scimAuth` resolves the workspace before any handler | PASS |
| Transactions for multi-table operations; `LOCK.NO_KEY_UPDATE` with `lock.of` for non-key updates; background work scheduled from `afterCommit`, non-fatally | Each SCIM write is one transaction with the target row locked; emails, avatar import and role re-evaluation are scheduled after commit | PASS |
| Per-item deletes with request context where events drive authorization or WebSocket processing | API keys, OAuth authentications and group memberships are removed one by one with context | PASS |
| Replace array and JSON attributes instead of mutating; reload in tests to verify persistence | Applies to `roleSyncIssues`, log JSON columns and user `flags`; tests reload | PASS |
| Use `Redis.ephemeralClient` for rate limits | Both SCIM limiters | PASS |
| Enforce limits while reading untrusted bodies | `koa-body` `jsonLimit` of 1 MB on `/scim/v2`, multipart disabled | PASS |
| Exact case-insensitive email equality within the workspace when linking accounts | `directoryUserProvisioner` matches on `lower(email)` and `teamId` under an advisory lock | PASS |
| Subscription-controlled emails check the subscription in `beforeSend` | The new emails are security and account notices in the `Authentication` category, not subscription-controlled, so the rule does not apply | PASS |
| Log sanitizing matches sensitive names regardless of case, underscores or hyphens | `DirectorySyncRedactor` uses the same matching rule and is tested with nested values | PASS |
| Add indexes for query performance; paginate large lists | Indexes listed in data-model.md; SCIM lists capped at 100, log list paginated, export capped | PASS |
| TypeScript rules: no `any`, avoid assertions, named exports, JSDoc on all exported members, class member order | Applied throughout; reviewed with `yarn tsc` and `yarn lint` | PASS |
| React and MobX rules: stores in `app/stores/`, stable props for list rows, `useComputed` for per-row checks | Managed-state badges read fields already on the row model; new stores follow existing ones | PASS |
| Tests: collocated, no new test directories, `// @vitest-isolate true` when mocking modules | Helper added as `server/test/ScimHelper.ts` beside `McpHelper.ts`; no new directory under test | PASS |
| Do not create new Markdown files; do not add translation strings by hand | Only the Spec Kit documents under `specs/`, which the task instructions exempt. No translation files are edited | PASS |

**Post-design re-check (after Phase 1)**: PASS. The data model and contracts introduce no violation. One deliberate complexity (a separate IdP membership table) is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── scim-api.md
│   └── management-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── plans.ts                      # + PlanFeature.DirectorySync
│   ├── team.ts                       # + TeamPreference.DirectorySync
│   └── user.ts                       # + DirectoryIdp, suspension source types
└── validations.ts                    # + DirectorySyncValidation limits

server/
├── env.ts                            # + DIRECTORY_SYNC_AVAILABILITY
├── types.ts                          # + AuthenticationType.SCIM, event types
├── services/web.ts                   # mount("/scim/v2", scim)
├── migrations/                       # new tables, columns and indexes
├── models/
│   ├── DirectoryConnection.ts        # new
│   ├── DirectoryRoleMapping.ts       # new
│   ├── DirectoryGroupMember.ts       # new
│   ├── DirectorySyncLog.ts           # new
│   ├── User.ts                       # new columns, manager clearing hook
│   ├── Group.ts                      # directoryConnectionId, scoped name validator
│   ├── Team.ts                       # TeamFlag.DirectorySync
│   ├── base/Model.ts                 # no self-actor fallback for SCIM creates
│   └── index.ts
├── policies/
│   ├── directorySync.ts              # new: configureDirectorySync, manageDirectorySync
│   ├── user.ts                       # managed people read-only, activate rule
│   ├── group.ts                      # directory-owned groups read-only
│   └── utils.ts                      # isDirectorySyncAvailable, isDirectoryManager
├── presenters/
│   ├── directoryConnection.ts        # new
│   ├── directoryRoleMapping.ts       # new
│   ├── directorySyncLog.ts           # new
│   ├── user.ts, group.ts, team.ts    # managed-state fields
├── commands/
│   ├── directoryUserProvisioner.ts   # create, link, update
│   ├── directoryUserSuspender.ts     # deactivate and reactivate
│   ├── directoryGroupSyncer.ts       # groups and membership
│   └── directoryRoleApplier.ts       # apply resolved roles, keep group_users in step
├── utils/
│   ├── DirectoryRoleResolver.ts      # pure FR-020/FR-021 resolution
│   ├── DirectorySyncRedactor.ts      # credential removal for the log
│   └── scim/                         # filter parser, PATCH normalizer, serializers, errors
├── routes/
│   ├── scim/
│   │   ├── index.ts                  # Koa app, body parser, error handler
│   │   ├── middlewares/              # scimAuth, scimRateLimit, scimLog
│   │   ├── users.ts, groups.ts, discovery.ts, schema.ts
│   └── api/
│       ├── directorySync/            # directorySync.*, directoryRoleMappings.*, directorySyncLogs.*
│       ├── users/, groups/, teams/   # refusals for managed records
│       └── index.ts
├── emails/templates/
│   ├── DirectoryWelcomeEmail.tsx
│   ├── DirectoryEmailChangedEmail.tsx
│   ├── DirectoryIntegrationsStoppedEmail.tsx
│   └── DirectoryTokenChangedEmail.tsx
├── queues/tasks/
│   ├── DirectoryRoleSyncTask.ts
│   └── CleanupDirectorySyncLogsTask.ts
└── test/
    ├── ScimHelper.ts                 # tokens and IdP-shaped payloads
    └── factories.ts                  # buildDirectoryConnection and friends

app/
├── models/                           # DirectoryConnection, DirectoryRoleMapping, DirectorySyncLog; User and Group fields
├── stores/                           # matching stores, registered in RootStore
├── hooks/useSettingsConfig.ts        # Directory sync entry
├── scenes/Settings/
│   ├── DirectorySync.tsx             # Overview, Setup, Roles, Log tabs
│   ├── Authentication.tsx            # on/off switch
│   ├── Users.tsx, Groups.tsx, GroupMembers.tsx
│   └── components/                   # token dialog, mapping table, log table, managed badges
├── menus/ or actions/                # "Allow managing directory sync" row action
└── scenes/Settings/…Events           # "Directory sync" actor label in the audit trail
```

Tests are collocated beside each new file as `*.test.ts`.

**Structure Decision**: The existing monorepo layout is kept: `server/` for the API and workers, `app/` for the web client, `shared/` for types used by both. The feature is built in core rather than as a plugin because it changes core models, policies and screens, and because plugins can only register RPC routers under `/api` (research R1). The only new top-level surface is the `/scim/v2` mount in `server/services/web.ts`.

## Design overview

### Request path for `/scim/v2`

```text
request
 → availability check (404 when off for the installation)
 → JSON body parser (1 MB, no multipart)
 → scimAuth: failed-auth throttle by IP → token hash lookup → workspace switch, team and plan checks → uniform 401
 → per-token limit (50/s)
 → scimLog: capture, redact, insert after the response is sent
 → SCIM error handler
 → route: zod validation → scoped loaders (always with teamId) → command in one transaction → serializer
```

### Security properties carried from the spec, and where they are enforced

| Property | Enforcement point |
|----------|-------------------|
| Token alone selects the workspace, nothing crosses workspaces (FR-003, FR-004) | `scimAuth` plus scoped loaders that put `teamId` in every `where`; identical `404` for foreign and unknown ids; two-workspace tests on every route |
| Leavers lose sessions, API keys and connected apps at once, and do not get them back (FR-016) | `directoryUserSuspender` in one transaction |
| Delete never removes an account or content (FR-005) | `DELETE /Users/{id}` calls the suspender only |
| Passwords and tokens never stored or logged (FR-007, FR-036) | Schema drops `password`; `DirectorySyncRedactor` runs before the log row exists; operational log lines carry no headers, bodies or query values |
| Directory cannot create admins unless an admin allows it, and directory managers cannot escalate (FR-021, FR-022) | `DirectoryRoleResolver`; admin-only abilities for the switch and Admin mappings; no email change for Admins while the switch is off (research R10) |
| Last admin protected (FR-018) | Existing `User.checkRoleChange` hook, translated to a SCIM error or a recorded flag |
| Admin suspensions are not lifted (FR-015) | `suspensionSource` |
| Welcome and email-change messages never sign anyone in (FR-026, FR-027) | Templates link to the workspace URL only |
| Management is interactive-session only (FR-032) | `auth({ type: AuthenticationType.APP })` on every management route |
| A provisioning token is useless against `/api`, and API keys are useless against `/scim/v2` | Distinct prefix and length; separate authentication code paths |
| Pushed groups never take over Outline groups, and guests gain no group access (FR-024) | `directoryConnectionId` scoping; `directory_group_members` with a non-guest projection into `group_users` |
| Photo import cannot be used to reach internal addresses (FR-013) | Background `UploadUserAvatarTask`, `https` only |

### Delivery order

Aligned with the spec's priorities, each step independently testable:

1. **Foundation**: types, env, availability helper, migrations, models, policies, `AuthenticationType.SCIM`.
2. **Connect (Story 3)**: enable/disable, token lifecycle, `/scim/v2` application with authentication, limits, discovery documents, log capture with redaction, Setup and Overview tabs.
3. **Leavers and joiners (Stories 1 and 2)**: Users resource, provisioner, suspender, emails, member list presentation.
4. **Groups and roles (Story 4)**: Groups resource, membership table, resolver, role sync task, Roles tab, read-only groups.
5. **Sync log (Story 5)**: list, detail, filters, download, clean-up task, Log tab.
6. **Helpdesk (Story 6)**: directory manager permission, settings visibility, admin notifications.
7. **Hardening**: isolation and redaction test matrices, IdP payload fixtures, metrics, load check, IdP validation suites.

### Risks

| Risk | Mitigation |
|------|------------|
| Sync log volume on large directories (potentially millions of rows in 30 days) | Narrow indexes, no body search index, response truncation, batched daily clean-up. Revisit partitioning if growth requires it |
| A 1,000-member change runs about 3,000 statements in one transaction | Per-item writes are required for correct events. Measured in the load check; batch size is the fallback lever |
| Code that assumes `ctx.auth.user` exists in hooks | Directory context has no user. Hooks touched by the commands are covered by tests and fixed where they assume an actor |
| Plan-level decisions that change behavior (research "Open items") | Listed for confirmation; each is isolated behind one check |
| Existing sign-in-time group sync (`external_groups`) and directory groups in the same workspace | Separate ownership columns, separate name scopes, covered by tests with both present |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no gate violations. One design choice adds a table that a simpler design would not need, recorded here for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate `directory_group_members` table in addition to `group_users` | Guests may not be group members in Outline, yet role mapping must know a Guest belongs to a pushed group, and SCIM must return what the IdP pushed | Using only `group_users` either gives guests access to every collection shared with the group, or deletes the membership that produced the Guest role so the role flips back on the next evaluation |
