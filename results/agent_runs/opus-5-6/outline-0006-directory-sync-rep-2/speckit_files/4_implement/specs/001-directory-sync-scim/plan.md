# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync-scim` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync-scim/spec.md`

## Summary

Let a company's IdP create, update, suspend and group people in Outline over SCIM 2.0, and let non-admin helpdesk staff run the connection safely.

The interface is a new Koa app at `/scim/v2`, authenticated by hashed, workspace-bound tokens. New `directory_*` tables record what the directory says; commands then apply the result to the existing `users`, `groups` and `group_users`. Three points shape the design:

- **Suspension ends access in the request's own transaction**, not in background jobs, so a slow queue cannot delay it.
- **Managed fields are protected in model hooks**, so the API, SSO sign-in and background tasks are all covered.
- **Any step toward Admin needs a token approved by an admin**, including adding someone to a group mapped to Admin.

Decisions and alternatives are in [research.md](./research.md) (cited as R1–R21).

## Technical Context

**Language/Version**: TypeScript 7, Node.js 22, 24 or 26 (per `package.json`)

**Primary Dependencies**: Koa 3, `@koa/router`, `koa-body`, Sequelize 6 with `sequelize-typescript`, Zod 4, Bull 4, `rate-limiter-flexible`, Hocuspocus 1.1; React 19, MobX 6, styled-components. No new dependencies.

**Storage**: PostgreSQL (12 new tables, 3 new `users` columns); Redis for queues, rate limits and collaboration messages

**Testing**: Vitest with collocated `*.test.ts` files and the factories in `server/test/factories.ts`; browser checks with the `verify-outline` skill

**Target Platform**: Linux server, cloud and self-hosted; responsive web client

**Project Type**: Web application in the existing monorepo (`app/`, `server/`, `shared/`)

**Performance Goals**: 25 requests per second per connection; suspension effective within 5 seconds at the median and 60 seconds at the 99th percentile; role changes for 9,000 people within one minute

**Constraints**: Requests are all-or-nothing; 1 MB bodies and 1,000 member changes; no secret in any log, queue payload or trace; no required configuration for self-hosting

**Scale/Scope**: 9,000 people per workspace checked every 40 minutes, or about 325,000 log rows a day; 61 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before | After | How |
|---|---|---|---|
| Existing stack, no unneeded dependencies | Pass | Pass | None added |
| Thin routes; logic in models and commands; Zod validation; presenters | Pass | Pass | See the structure below |
| Policies checked before data access | Pass | Pass | New abilities in `policies/directorySync.ts`; hooks as a second layer |
| Credential routes are session-only | Pass | Pass | All `directorySync.*` use `AuthenticationType.APP` |
| Transactions, `NO_KEY_UPDATE` locks, indexes | Pass | Pass | R13; exception below |
| Post-commit work is optional and non-fatal | Pass | Pass | Outbox makes linked changes durable (R14) |
| One-time links consumed atomically | Pass | Pass | Conditional `UPDATE` (R16) |
| `Redis.ephemeralClient` for limits | Pass | Pass | R3 |
| Emails recheck the recipient in `beforeSend` | Pass | Pass | All new templates |
| Sensitive data never in plain text or logs | Pass | Pass | R2, R15, R16 |
| No new Markdown files | Pass | Pass | Only Spec Kit documents, which the request exempts |

No unresolved clarifications remain.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync-scim/
├── plan.md              # This file
├── research.md          # Decisions R1–R21
├── data-model.md        # Tables, states, indexes, shared rules
├── quickstart.md        # Validation guide
├── contracts/
│   ├── scim.md          # Interface used by IdPs
│   └── app-api.md       # RPC endpoints, welcome sign-in, screens, email, audit, metrics
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files, with the main existing files that change:

```text
shared/
├── types/                               # DirectoryProvider, PlanFeature.DirectorySync
├── utils/EventHelper.ts                 # new audit events
└── validations.ts                       # directory limits

server/
├── env.ts, .env.sample                  # SCIM_ENABLED
├── main.ts                              # skip the default limiter for /scim
├── services/web.ts                      # mount /scim
├── types.ts                             # AuthenticationType.SCIM, event types
├── migrations/                          # new tables, users columns, indexes
├── models/
│   ├── Directory*.ts                    # 12 models, see data-model.md
│   ├── User.ts, Group.ts, GroupUser.ts  # governance hooks, title, holds
│   ├── TeamDomain.ts                    # end links when a domain is removed
│   └── helpers/
│       ├── DirectorySyncHelper.ts       # availability, governance, effective links
│       └── DirectoryRoleHelper.ts       # role resolution, protected people, refusals
├── commands/
│   ├── directoryUserProvisioner.ts      # create, link, update, reactivate
│   ├── directoryGroupUpdater.ts         # groups, members, projection, affected roles
│   ├── userDirectorySuspender.ts        # end all access (R9)
│   ├── directoryConnectionUpdater.ts    # turn on/off, tokens, approval
│   ├── directoryHandoverReassigner.ts
│   ├── userProvisioner.ts               # keep directory values on SSO sign-in
│   ├── groupsSyncer.ts                  # skip directory groups
│   └── teamPermanentDeleter.ts          # include new tables
├── policies/
│   ├── directorySync.ts
│   └── user.ts, group.ts                # governed state, lifting a suspension
├── presenters/
│   ├── directory*.ts
│   └── user.ts, event.ts
├── routes/
│   ├── scim/
│   │   ├── index.ts, users.ts, groups.ts, discovery.ts, schema.ts
│   │   ├── middlewares/                 # auth, limits, transaction, errors, log
│   │   └── utils/                       # filter, patch, presenter, DirectoryLogRedactor
│   ├── api/directorySync/               # RPC endpoints
│   ├── api/users/, groups/, events/
│   └── auth/welcome.ts
├── queues/tasks/
│   ├── DirectoryReconcileRolesTask.ts
│   ├── DirectoryPropagationTask.ts      # linked workspaces
│   ├── DirectorySyncMaintenanceTask.ts  # hourly: lost eligibility, outbox sweep
│   ├── DirectorySyncLogTask.ts          # retry a failed log insert
│   ├── DirectoryHandoverTask.ts         # daily
│   ├── CleanupDirectorySyncLogsTask.ts  # daily
│   └── UploadUserAvatarTask.ts          # directory photos; ignore outdated jobs
├── emails/templates/Directory*.tsx      # 6 templates
├── logging/                             # "scim" category, Metrics.distribution
└── utils/authentication.ts              # revoke welcome links on other sign-ins

app/
├── models/, stores/                     # directory models and stores; User additions
├── scenes/
│   ├── Welcome.tsx
│   └── Settings/
│       ├── DirectorySync.tsx
│       ├── Authentication.tsx, Profile.tsx, APIAndAccess.tsx
│       └── components/DirectorySync/, UsersTable.tsx, GroupsTable.tsx
├── components/ManagedByBadge.tsx
├── hooks/useSettingsConfig.ts
└── routes/                              # /welcome
```

**Structure Decision**: Build in core rather than as a plugin (R1). The feature changes core models, policies and sign-in, and plugins can only add routes under `/api`.

## Request Flow

1. Check the token shape, look it up, check availability, then apply the connection's limit (R2, R3).
2. Parse the body, up to 1 MB. A malformed body is refused and logged without its content.
3. For writes, open a transaction, lock the connection row and recheck it (R13).
4. Resolve the target, link it if unmanaged, and check for conflicts, protected people and the last admin.
5. Save directory state, apply it to Outline, add audit events and outbox rows, and commit.
6. Respond with the state read back from the database.
7. Afterwards: write the redacted log entry, metrics and log line; publish the collaboration disconnect; schedule email, photo and linked-workspace jobs. For a refusal, record the problem and alert in a separate transaction.

## Delivery Order

Each step can be tested on its own. The user stories are from the spec.

1. **Foundation**: migrations, models, availability, environment variable, audit support, governance rules
2. **US1 Connect**: tokens, authentication, limits, errors, discovery, reads, redacted log writing, on/off screen
3. **US2 Leaver**: suspension command, holds, last-admin rule, alerts
4. **US3 Joiner**: create, link, update, photos, managed fields, welcome and email-change messages
5. **US4 Groups and roles**: groups, projection, mappings, role updates
6. **US5 Helpdesk**: permission, approval, protected people
7. **US6 Sync log**: screen, filters, download, cleanup
8. **US8 Handover**, then **US7 Linked workspaces**: both independent of each other
9. **Hardening**: load check, redaction and isolation tests, IdP test suites

Step 5 must not ship without the approval rule from step 6. Until then, refuse every admin change made through a token. Redaction ships in step 2, before any entry is stored. Items are captured for handover from step 3, so none are lost before the screen exists.

## Testing Focus

Beyond ordinary coverage, these need explicit tests:

- **Isolation**: every SCIM route with ids, emails and members from an unlinked workspace; answers must be the same as for unknown values
- **Every write route** to a governed field, including SSO sign-in and avatar tasks
- **Escalation**: each path in R12, including adding unmanaged people
- **Concurrency**, with separate transactions: two creates for one email; two updates to one group; two admins removed at once; turning off during a write
- **Suspension**: credentials unusable at commit with no worker running; quick reactivation does not revive them
- **Redaction**: nested values, `PATCH` paths, case variants, filters, the token echoed in a body, and the retry job's payload
- **Recorded IdP requests** as fixtures for all four IdPs

## Risks

| Risk | Response |
|---|---|
| Spec decisions that change the PRD still need sign-off | Listed in the spec. Items 2, 4, 5 and 6 would change the design most; confirm before steps 3, 4 and 6. |
| Interpretations made here: adopting on write (R6), existing role differences (R11), reseeding on turn-on (R20) | Marked **(confirm)** in research |
| Admins lose Admin if people arrive before groups | Warning when turning on, last admin kept, alert email. As the spec accepts. |
| Log growth for large tenants | Batched cleanup, measured under load, partitions as fallback (R15) |
| Email mismatch in a linked workspace leaves an account a later deactivation cannot find | Shown as an unresolved problem in the overview |
| Large membership changes hold locks for seconds | Row locks taken in a fixed order; the 1,000 limit; measured under load |

## Complexity Tracking

| Exception | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `FOR SHARE`/`FOR UPDATE` on the connection row instead of `NO_KEY_UPDATE` alone | Nothing may start after turning off, while requests still run in parallel | `NO_KEY_UPDATE` in every request would run a connection's requests one at a time |
| Outbox table for linked workspaces | A lost job would leave a leaver with access | Scheduling after commit loses the change if Redis is down |
| 12 new tables | Directory state, tokens, links, log, problems and handover have different lifetimes and access rules | Columns or JSON on `users` and `teams` could not give uniqueness, history or row locks |
