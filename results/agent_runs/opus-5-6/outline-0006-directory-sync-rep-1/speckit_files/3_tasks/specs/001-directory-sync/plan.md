# Implementation Plan: Directory Sync (SCIM 2.0 provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

**Sign-off needed**: The spec's seven departures from the PRD, and the seven further choices in [research.md](./research.md#decisions-made-without-the-prd-owners), have not been approved by Product and Engineering. This plan assumes they stand.

## Summary

Add a SCIM 2.0 API at `/scim/v2` so an identity provider can manage people, groups and roles in Outline, with settings, a sync log, linked workspaces, welcome links and a handover of leavers' credentials.

The API is a separate Koa app inside the existing web service, authenticated by a workspace token instead of a person. It writes to the existing `users` and `groups` tables, so permissions, sign-in and real-time updates keep working. New tables hold what the IdP said. Four ideas carry most of the design:

1. **IdP state and Outline state are stored separately.** This lets a manual suspension outrank the IdP, lets a Guest stay in a mapped group, and lets sync be turned off and on again safely.
2. **Protection is enforced in the `User` model**, not only in routes, so SSO sign-in, API keys and future code cannot bypass it.
3. **The connected workspace is changed in one transaction; each linked workspace follows in its own**, from a record saved in the first. A failure is retried without undoing a suspension.
4. **Reused list answers are tied to a version in Postgres**, so they can be neither stale nor shared between customers.

## Technical Context

**Language/Version**: TypeScript 7 in strict mode; Node.js 22, 24 or 26 as set in `package.json`

**Primary Dependencies**: Koa 3, `@koa/router`, `koa-body`, Sequelize 6 with sequelize-typescript, Zod 4, Bull, `rate-limiter-flexible`; React 19, MobX, styled-components. **No new dependencies.**

**Storage**: PostgreSQL (10 new tables, changes to `users`, `external_groups` and `events`); Redis for queues, rate limits and reused list answers

**Testing**: Vitest with collocated `.test.ts` files, `server/test/factories.ts` and `TestServer`; the `verify-outline` skill for browser checks

**Target Platform**: Linux server, cloud and self-hosted; modern browsers

**Project Type**: Web application in an existing monorepo (`app`, `server`, `shared`, `plugins`)

**Performance Goals**: 50 requests per second per token; deactivation effective in under 5 seconds (median) and 60 seconds (99th percentile); mapping changes for 9,000 people within one minute; log entries visible within one second

**Constraints**: Group writes of 1,000 members are all-or-nothing; reads always show completed changes; no credentials in stored logs; no access to workspaces without an approved link

**Scale/Scope**: 9,000-person directories; about 10 million log entries per customer in 30 days; 58 functional requirements in 8 user stories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still an unfilled template, so it sets no gates. The repository's rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing stack and structure, no new dependencies | Pass | Pass: in-house parser for a small, fixed grammar |
| No new Markdown files outside `specs/` | Pass | Pass: setup guides go on the docs site |
| Thin routes, logic in models and commands, presenters for output | Pass | Pass |
| Policies checked on the server for every action | Pass | Pass: abilities listed per endpoint |
| Credential routes accept only `AuthenticationType.APP` | Pass | Pass: all management endpoints |
| Multi-table writes in transactions; `NO_KEY_UPDATE` locks; optional work scheduled from `afterCommit` | Pass | Pass: lock order in the data model |
| Bulk changes affecting access emit one event per item | Pass | Pass: accepted cost for large groups, measured early |
| Limits applied while reading untrusted input | Pass | Pass: 5 MB, enforced during reading |
| Cached request data and limits use `Redis.ephemeralClient` | Pass | Pass |
| Email recipients rechecked in `beforeSend` | Pass | Pass |
| Tests for critical paths next to the code | Pass | Pass |
| License controls respected | Pass | Pass: new plan feature; existing checks unchanged |

No unjustified violations. The number of new tables is explained under [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R13, and conflicts in existing code
├── data-model.md              # Tables, states, validation, locks, migrations
├── quickstart.md              # Validation scenarios
├── contracts/
│   ├── scim-api.md            # What identity providers use
│   ├── management-api.md      # Settings endpoints, permissions, audit events
│   └── web-and-email.md       # Welcome sign-in, emails, pages
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

New files, plus existing files that change (marked `*`).

```text
server/
├── env.ts *                                 # SCIM_ENABLED, SCIM_GENERAL_AVAILABILITY
├── types.ts *, context.ts *                 # Directory connection as the actor
├── services/web.ts *                        # Mount /scim/v2 before CSRF and CSP
├── migrations/                              # Tables and columns; then concurrent indexes
├── models/
│   ├── DirectoryConnection.ts, DirectoryUser.ts, DirectoryGroupUser.ts
│   ├── DirectoryRoleMapping.ts, DirectoryLink.ts, DirectoryPropagation.ts
│   ├── DirectoryWelcomeLink.ts, DirectoryHandover.ts
│   ├── DirectoryAlert.ts, DirectorySyncLog.ts
│   ├── User.ts *, Group.ts *, GroupUser.ts *, ExternalGroup.ts *
│   ├── Event.ts *, Team.ts *, TeamDomain.ts *
│   ├── base/Model.ts *                      # Team and connection on events
│   └── helpers/DirectorySyncHelper.ts, DirectoryRoleHelper.ts
├── commands/
│   ├── directoryUserProvisioner.ts          # Create, match, update
│   ├── directoryUserSuspender.ts            # Suspend and reactivate, with credentials
│   ├── directoryGroupUpdater.ts
│   ├── directoryChangePropagator.ts         # One linked workspace, one transaction
│   ├── directoryDisabler.ts
│   ├── directoryHandoverAccepter.ts
│   └── userProvisioner.ts *                 # Respect protected fields; email lock
├── routes/
│   ├── scim/
│   │   ├── index.ts, users.ts, groups.ts, discovery.ts, schema.ts
│   │   ├── middlewares/                     # scimAuth, scimRateLimiter, scimLogger, scimErrorHandler
│   │   └── utils/                           # ScimFilter, ScimPatch, ScimListCache, DirectoryLogRedactor
│   ├── auth/
│   │   ├── index.ts *
│   │   └── directoryWelcome.ts              # Welcome sign-in
│   └── api/
│       ├── directorySync/, directorySyncLogs/
│       ├── directoryLinks/, directoryHandovers/
│       └── users/ *, groups/ *, events/ *
├── policies/                                # directoryConnection.ts; user.ts *, group.ts *, team.ts *
├── presenters/                              # scimUser, scimGroup, directory*; user *, externalGroup *, event *
├── emails/templates/                        # Five new templates
├── queues/
│   ├── processors/                          # DirectoryProcessor; UserSuspended *, UserCreated *, TeamUpdated *
│   └── tasks/                               # Role evaluation, propagation, log retry, cleanup,
│                                            # handover email, eligibility; CleanupDemotedUser *,
│                                            # UploadUserAvatar *
├── utils/oauth/OAuthInterface.ts *          # Refuse suspended users
└── logging/Metrics.ts *                     # timing()

shared/
├── types/                                   # DirectoryProvider, PlanFeature *, AuthenticationType *
└── utils/EventHelper.ts *

app/
├── models/, stores/                         # DirectoryConnection, DirectorySyncLog, DirectoryLink, DirectoryHandover
├── models/User.ts *, Group.ts *
├── scenes/Settings/DirectorySync/           # Overview, Setup, Roles, Log, Links
├── scenes/Settings/DirectoryHandover.tsx
├── scenes/Settings/                         # Authentication *, Security *, Users *, Profile *
├── scenes/Login/DirectoryWelcome.tsx
├── actions/definitions/users.tsx *
├── components/UserHoverCard.tsx *           # Title
├── routes/index.tsx *, settings.tsx *
└── hooks/useSettingsConfig.ts *
```

**Structure Decision**: The feature is part of the core `server` and `app` code, because it changes core models and sign-in and needs its own mount point (research R1). Files follow the existing layout with a `Directory` prefix.

The welcome routes are registered directly in `server/routes/auth/`, not in the email plugin. That plugin only registers email sign-in as a provider, which a workspace can turn off, while welcome links must keep working (FR-048).

## Delivery Order

Each step can be released behind `TeamFlag.DirectorySync`.

| Step | Scope | Depends on | Main risk to test |
|---|---|---|---|
| 0. Foundation | Migrations, models, actor and event changes, policies, SCIM app with auth, limits, errors, **log recording with redaction and 30-day cleanup** | – | A credential reaching storage |
| 1. Joiners (US1) | Enable, token, Users API, matching, protection, list reuse | 0 | Isolation; stale reads |
| 2. Leavers (US2) | Suspension ownership, sessions, OAuth, **keeping credentials**, alerts | 1 | Deleting credentials that must be kept |
| 3. Roles and groups (US3) | Groups API, mapping, role evaluation | 1 | Guest groups; mapping changes during writes |
| 4. Directory managers (US4) | Permission, token confirmation, guard | 1, 3 | Any route to Admin |
| 5. Log page (US5) | Filters, details, download | 0 | Size |
| 6. Welcome (US6) | Links, pages, emails | 1 | Links used by scanners; reuse |
| 7. Linked workspaces (US7) | Codes, propagation, linked lookups | 2, 4 | Access without approval |
| 8. Handover (US8) | Daily email, assign, accept | 2 | Showing a secret to the wrong person |
| 9. Release | IdP validation, load test, security review, docs | All | – |

Three rules follow from this order:

- **Recording and redaction come first**, before any real IdP connects, although the log page comes later. The 30-day cleanup ships with recording, so no entry outlives its limit.
- **The 14-day removal task ships with step 2**, not step 8. Otherwise leavers' credentials would be kept with nothing to remove them.
- **The confirmation guard ships before directory managers can generate tokens.** Until step 4, only admins can.

US1 to US3 (all P1) are the first useful release for design partners.

## Test Strategy

| Area | What must be proven |
|---|---|
| Isolation | Every endpoint, with a second workspace, with a shared domain but no link, and after a link ends. Unlinked and unknown ids give identical responses |
| Redaction | A fixed set of passwords and tokens in headers, bodies, PATCH paths, URN keys, filters and errors, checked in the table and the download |
| Escalation | Each route to Admin with an unconfirmed token; a manager editing Admin mappings; rotation while a confirmed token is still valid |
| Leaver access | Sessions, live editing, API keys, access and refresh tokens, authorization codes, email codes, welcome links; then again after reactivation |
| Protection | A table of every existing route and command that can change a protected field, including SSO sign-in and MCP |
| Concurrency | Two creates with one email; SCIM and SSO sign-in together; a mapping change during a write; two last admins demoted together; one welcome link used twice |
| Linked retries | An old deactivation retried after a reactivation; an email change that was skipped, followed by deactivation |
| IdP behavior | Recorded Okta, Entra, JumpCloud and OneLogin requests as fixtures |
| Browser | The scenarios in [quickstart.md](./quickstart.md) through `verify-outline` |

Row-lock and after-commit behavior is tested with separate transactions, as `AGENTS.md` asks.

## Risks

| Risk | Response |
|---|---|
| Departures are not approved | Departures 1, 2 and 5 affect the design most. Decide before steps 2, 7 and 6 respectively |
| A 1,000-member write is too slow | Measure in step 3. Target under 15 seconds; the fallback is batched inserts that still emit every event |
| The log grows faster than planned | Measure with 10 million rows. The table can be partitioned later without an API change |
| Webhook consumers expect `actorId` | Release note; design partners first |
| A directory rule demotes many admins on day one | Setup warning, mapping preview, last-admin protection |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 10 new tables | They have different owners, lifetimes and access rules: 30-day logs, 14-day handovers, 7-day links, permanent links between workspaces | JSON columns on the connection would lose foreign keys, uniqueness and row locks, on which isolation and single-use rules depend |
| `directory_group_users` besides `group_users` | Guests cannot be in Outline groups, but their role may come from one | Using `group_users` alone makes a Guest mapping undo itself |
| `directory_propagations` as a saved work list | Offboarding must reach linked workspaces even if Redis or the process fails after commit | A queue job alone can be lost without notice |
| A separate Koa app and auth middleware | SCIM has no user, and a different error format, content type and token | Extending `auth()` and `/api` would add exceptions to every existing route |
| Protection in both routes and the model | FR-020 covers "any route" | Route checks alone miss SSO sign-in and future code |
