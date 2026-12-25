# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Developers register an app once; account owners install it on chosen repositories with permissions they have reviewed. The app authenticates with an RS256 key, obtains tokens of at most one hour, acts as its own bot account or for a consenting user, and receives one webhook stream.

The approach adds no new service and reuses Gitea's OAuth2 provider, webhook delivery, avatars, audit log and outgoing-request policy. Three ideas carry the security model:

1. **Credentials carry identifiers, not permissions.** App tokens become a new kind of Gitea's existing external-doer data. Every check re-reads the installation, so suspensions and reductions apply from the next request on API, Git, LFS and packages ([R1](./research.md#r1-representing-an-app-as-the-acting-user), [R2](./research.md#r2-computing-permissions)).
2. **Refused unless listed.** API routes opt in to app tokens one by one and name their permission category ([R3](./research.md#r3-refusing-everything-else-by-default)).
3. **Approved never exceeds requested, and only an owner raises it.** Reductions are written to installations in the same transaction; increases wait for approval ([R10](./research.md#r10-storing-permissions-and-events-approval)).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`; module `gitea.dev`); TypeScript on Node.js ≥ 22.18; Go HTML templates

**Primary Dependencies**: Existing only: chi, XORM, `golang-jwt/jwt/v5` 5.3.1, Prometheus client, Fomantic UI and Tailwind (`tw-*`). No new dependency

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM, with one migration (370); logos in the existing avatar storage

**Testing**: Go unit tests with fixtures, Go integration tests (`tests/integration`), migration tests, Vitest, Playwright (`tests/e2e`)

**Target Platform**: Gitea server on Linux, macOS, Windows and FreeBSD; single process or several sharing database, cache and storage

**Project Type**: Web application with REST API; server-rendered pages in one repository

**Performance Goals**: At least 95% of events reach a healthy receiver within one minute (SC-008). At most three extra indexed queries per repository permission check for an app token, and none for other credentials. One extra indexed query per webhook-producing event

**Constraints**: Revocation effective from the next request; private data of uncovered repositories never revealed; no secret in logs, audit entries or errors; no user-triggered request to an internal address the administrator has not allowed; behaviour of existing credentials unchanged; feature freeze 5 February 2027 for release 1.29

**Scale/Scope**: 9 user stories, 58 functional requirements; 100 apps per owner by default; 10 new tables and 6 changed ones; about 25 new API operations and 15 pages. Installations with thousands of repositories, and instances with millions, are filtered in SQL

No item needs clarification; open points were decided in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules are those in `AGENTS.md` and `docs/guidelines-*.md`, so they serve as gates. **Recommendation**: fill in the constitution before the next feature.

| Gate | Before research | After design | How |
|---|---|---|---|
| Verify before claiming | Pass | Pass | Findings were read in the code; [open verifications](#open-verifications) lists what was not |
| Prior art in GitHub and GitLab | Pass with note | Pass with note | [R21](./research.md#r21-prior-art), from general knowledge and not re-checked online |
| Dependency direction `cmd → routers → services → models → modules` | Pass | Pass | `models/perm/access` imports `models/app`, never the reverse |
| No code for theoretical cases; realistic ones decided by people | Pass | Pass | **⚠ Review** marks in research; `jti` tracking and rate limits left out |
| Minimal migrations, partial sync | Pass | Pass | One migration, additive only |
| Read-then-write guarded | Pass | Pass | Conditional updates or `globallock` for limits, keys, approval and codes |
| API conventions (status codes, pagination, Swagger, structs) | Pass | Pass | [contracts/rest-api.md](./contracts/rest-api.md); one deviation: `422` for empty lists, explained there |
| Lists paginated with unique tiebreaker | Pass | Pass | Ordered by `id` |
| New settings documented | Pass | Pass | `app.example.ini` and a documentation pull request |
| Only `locale_en-US.json` edited | Pass | Pass | [contracts/web-ui.md](./contracts/web-ui.md) |
| Fewest, fastest tests; unit tests first | Pass | Pass | [Test strategy](#test-strategy) |
| No new dependency without need | Pass | Pass | None |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── spec.md
├── checklists/requirements.md
├── plan.md                      # This file
├── research.md                  # Phase 0: decisions R1–R21
├── data-model.md                # Phase 1: tables, rules, state transitions
├── quickstart.md                # Phase 1: end-to-end validation
├── contracts/
│   ├── permissions.md           # What each category allows, route by route
│   ├── app-authentication.md    # Assertions, installation tokens, user tokens
│   ├── rest-api.md
│   ├── manifest.md
│   ├── webhooks.md
│   ├── web-ui.md
│   ├── configuration.md         # [apps], cron, metrics
│   └── audit-events.md
└── tasks.md                     # Phase 2, created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; others are changed.

```text
modelmigration/
├── migrations.go
└── v29/v370.go                          + tables and columns
models/
├── app/                                 + app, key, installation, token, request,
│                                          manifest, commit, permission, event, grant
├── user/{user_extdata,user_system,user}.go    doer kinds, IsAppBot
├── perm/access/repo_permission.go       app permission computation
├── repo/repo_list.go                    coverage conditions
├── packages/                            repository filter
├── webhook/{webhook,webhook_system,hooktask}.go
├── git/protected_branch.go              bots in allowlists, not as approvers
├── auth/oauth2.go                       clients owned by bots
├── activities/notification*.go          app notifications
├── issues/{issue,comment}.go, repo/release.go    via_app_id
├── audit/action.go
└── fixtures/app*.yml                    +
modules/
├── setting/apps.go                      +
├── structs/app.go                       +
├── webhook/type.go                      member, installation events
├── egress/policy/                       "is this address public"
└── metrics/collector.go
services/
├── app/                                 + register, keys, install, approve, suspend, tokens,
│                                          manifest, logo, requests, cleanup
├── auth/{app_assertion,app_token}.go    +
├── auth/{group,basic,oauth2}.go
├── oauth2_provider/access_token.go
├── webhook/{webhook,deliver,notifier}.go
├── notify/                              member notifications
├── packages/, lfs/server.go, context/package.go
├── repository/{push,transfer,delete}.go
├── user/, org/, asymkey/                bot guards, lifecycle
├── mailer/mail_app.go                   +
├── convert/app.go                       +
└── cron/tasks_basic.go
routers/
├── api/v1/api.go                        route marks and gate
├── api/v1/app/                          + app, installation, management endpoints
├── api/v1/swagger/{app,options}.go      + app.go
├── api/packages/                        token exchange, shared indexes
├── common/                              app access middleware
├── private/{internal_repo,hook_pre_receive}.go
├── web/app/                             + directory, app page, install, manifest
├── web/shared/app/                      + settings and installations for users and organizations
├── web/{admin,org,user}/, web/repo/setting/
├── web/auth/oauth2_provider.go
├── web/repo/githttp.go
└── web/web.go
templates/
├── app/                                 +
├── shared/app/                          + permission list, badge, settings
├── admin/apps/, mail/org/app_*.tmpl     +
└── {user,org,repo}/settings/, repo/
web_src/js/features/apps.ts              + repository choice on install
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/
├── integration/app_*_test.go            +
└── e2e/apps.test.ts                     +
```

**Structure Decision**: Follow Gitea's layers. App logic is in `models/app` and `services/app`; elsewhere there are only small connections. User and organization pages share handlers in `routers/web/shared/app`, as secrets and packages do today.

## Implementation Order

Each phase can be merged separately. Until the Phase C checks pass, `[apps] ENABLED` defaults to `false` on the development branch, so that an incomplete permission model is never exposed.

| Phase | Content | Requirements | Depends on |
|---|---|---|---|
| **A. Foundation** | Settings, migration, bot accounts and their guards, permission and event types, doer kinds, permission computation, list conditions, API gate and route marks | FR-003–005, 019–021, 054 | – |
| **B. Register and install** (Story 1) | App settings, keys, directory, install page, installations, audit, management API | FR-001, 002, 006–008, 012–015, 041 (upload), 055, 057, 058 | A |
| **C. Work as the app** (Story 2) | Assertions, installation tokens, Git, LFS, packages, the paths in [R5](./research.md#r5-actions-that-outlive-or-escape-the-request) | FR-009–011, 017, 018, 020, 022, 023, 051, 052 | B |
| **D. Stop** (Story 3) | Suspend, uninstall, instance-wide suspension, lifecycle of repositories and accounts | FR-032–034 | C |
| *Design-partner beta: A–D* | | | |
| **E. Webhooks** (Story 4) | App webhooks, eligibility checks, lifecycle events, `member`, deliveries | FR-045–049 | D |
| **F. Evolve** (Story 7) | Approval, notifications, email, **Updated** marks | FR-029–031 | D |
| **G. Act for a user** (Story 5) | OAuth2 client, limits, revocation, badge | FR-024–028 | D |
| **H. Manifest** (Story 6) | Draft, confirmation, exchange, logo from URL | FR-035–044 | B |
| **I. Repository and site** (Stories 8, 9) | Apps tab, requests, allowlists, admin list, metrics | FR-016, 050, 053, 056 | D, F |

- Permissions of an app that has installations stay **read-only until phase F**. Lowering them could be offered earlier, but splitting the form is not worth it.
- E, F, G and H are independent of each other after D and can proceed in parallel.
- If time runs short before the freeze, the specification's priorities put phase I last. The instance-wide suspension is therefore part of D.
- FR-051 is in phase C, because bots can submit reviews as soon as their tokens work.
- Phase D includes a minimal `/-/admin/apps` with suspend and unsuspend; phase I completes the page.

## Test Strategy

| Level | Covers |
|---|---|
| Unit | Permission computation (table: credential × installation state × category), pending changes and reductions, event mask, assertion claims, manifest validation, logo fetch against a local server, eligibility before delivery |
| Unit over the route table | Marked routes equal the expected list ([contracts/permissions.md](./contracts/permissions.md#test-obligation)) |
| Integration | The out-of-scope requests of SC-005 on API, Git, LFS and packages for both kinds of token; next-request effect of suspend, uninstall, deselect and lower (SC-003); simultaneous exchange of a manifest code; lists and `X-Total-Count`; bot credential guards |
| Migration | 370 on all four databases |
| E2E | Install with a selection; approve a change; manifest confirmation while signed in |

Existing tests for access tokens, deploy keys and Actions must pass unchanged, since the shared permission code changes.

## Risks

| Risk | Mitigation |
|---|---|
| A path is missed where a token gains more access | Refusal by default, computation in one place, route test, SC-005 test matrix, separate security review of phases A, C and G before the beta |
| Changes to shared permission code affect other users | App branch is taken only for app doer data; existing tests unchanged |
| Package filter hides packages from index generation, damaging a shared index | Index builders drop the filter explicitly; a test uploads with a limited token and checks that other packages stay listed |
| App webhooks treated as default webhooks and copied to repositories | `app_id = 0` in all such queries, with a test |
| Freeze in six weeks | Phases mergeable one by one; beta after D; phase I can move to 1.30 except where the release depends on it |

## Points for Reviewers

These extend the specification's own list of [decisions to confirm](./spec.md#decisions-that-change-or-resolve-the-prd).

1. User tokens apply the lower-of rule per category literally: readers cannot comment through an app ([R2](./research.md#r2-computing-permissions)).
2. *Selected* installations cannot use APT, DNF, APK or Pacman indexes ([R11](./research.md#r11-packages)).
3. Reuse of refresh tokens is detected only if the instance setting is on ([R8](./research.md#r8-user-tokens)).
4. `USER_TOKEN_LIFETIME` is capped at 8 hours because of SC-007.
5. *contents: write* includes workflow files; the consent text says so.
6. There is no API to create an installation ([contracts/rest-api.md](./contracts/rest-api.md#manage-organization-installations)).

## Open Verifications

Not blocking, but to be confirmed during the phase named:

- **A**: XORM handling of embedded structs in all queries used, and `&` in bulk updates on MSSQL.
- **A**: the bot's commit address (`releasedesk[bot]@<NO_REPLY_ADDRESS>`) is accepted by Git and resolves back to the bot.
- **C**: that every query in `models/packages` and its per-type subpackages passes through the repository filter; the design assumes so, but only the main ones were read.
- **C**: GitHub's current field names and status codes, against its documentation.
- **E**: the notifier methods for `repository` and release events supply everything the installation lookup needs.

## Complexity Tracking

No gate is violated; nothing to justify.
