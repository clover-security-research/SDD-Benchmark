# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Gitea Apps are registered integrations with their own bot account, installed by account owners on chosen repositories, and working with short-lived tokens as the bot or, with consent, for a user.

The approach extends mechanisms Gitea already has for limited credentials. An app token becomes a new kind of doer data, like Actions tasks and deploy keys, so one permission evaluator covers the API, Git, LFS and packages. Access is evaluated from the database on every request, which makes suspension immediate. App tokens are refused by default on every API and web route, and allowed only on a reviewed list. OAuth2, webhooks, avatars, notifications, audit and outgoing-request policies are reused.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); TypeScript and Go HTML templates for pages

**Primary Dependencies**: chi, XORM, `golang-jwt/jwt/v5`, Prometheus client, Fomantic-UI and Tailwind. No new dependencies.

**Storage**: SQLite, MySQL, PostgreSQL or MSSQL through XORM; avatar storage for logos. Nine new tables and columns on eight existing ones: [data-model.md](data-model.md)

**Testing**: `go test`, `tests/integration`, migration tests, Playwright in `tests/e2e`

**Target Platform**: Gitea server on all supported systems, including several nodes sharing a database

**Project Type**: Web application, one Go module with server-rendered pages

**Performance Goals**: 95% of events reach a responsive app within 30 s (SC-009). App state is loaded once per request, and lists filter repositories in SQL rather than one by one. Other requests gain no queries, except one app lookup per OAuth2 token request.

**Constraints**:

- Access ends at the next request after suspension, on every surface; nothing about app access is cached between requests.
- Bot tokens last at most 1 hour and user tokens at most 24.
- Private keys, secrets and tokens are never stored readable or logged. The webhook secret is the exception: it signs requests and is stored like other webhook secrets.
- Behavior of existing tokens, OAuth2 applications, webhooks and bot accounts does not change.

**Scale/Scope**: 100 apps per owner by default, thousands of installations per app; 10 user stories, 68 requirements, about 10 pages and 40 endpoints

All unknowns are resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Dependencies flow `routers → services → models → modules` | Pass | Pass; `models/app` stays below `models/repo` ([R2](research.md#r2-repository-permission)) |
| Prior art in GitHub and GitLab checked | Pass | Pass ([R20](research.md#r20-prior-art)) |
| GitHub-compatible paths and fields where possible | Pass | Pass; differences are listed in R20 |
| API inputs and outputs in `modules/structs`, Swagger, pagination | Pass | Pass ([rest-api.md](contracts/rest-api.md)) |
| Works on all four databases; read-then-write is guarded | Pass | Pass; conditional updates and `globallock` |
| Migrations only where needed | Pass | Pass; two, additive |
| Configuration in `app.example.ini` and documentation | Pass | Pass ([configuration.md](contracts/configuration.md)) |
| No code for theoretical edge cases | Pass | Pass; each addition traces to a requirement or a bypass found in the code |
| Fewest, fastest tests | Pass | Pass; table-driven unit tests, few integration tests |
| Focused, reviewable pull requests | Pass | Pass; see [Delivery](#delivery) |

No violations, so Complexity Tracking is omitted.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── permissions.md     # categories, allowed operations, refusals
│   ├── rest-api.md
│   ├── webhooks.md
│   ├── manifest.md
│   ├── configuration.md   # settings, metrics, audit
│   └── web-ui.md
└── tasks.md               # created by /speckit-tasks
```

### Source Code (repository root)

```text
models/
├── app/                       # NEW: app, key, installation, token, session, manifest, request, commit; coverage
├── user/                      # doer data kinds, app bot creation and checks
├── perm/access/               # app evaluator in repo_permission.go
├── repo/repo_list.go          # DoerTokenAllowsRepo, DoerTokenRepoCond
├── packages/                  # repository restriction on lookups
├── auth/oauth2.go             # app_id
├── webhook/                   # app_id, delivery columns, system webhook queries
├── git/protected_branch.go    # allowlists; reviewer check in models/issues/review.go
├── issues/, repo/release.go   # via_app_id
├── activities/                # app notifications
└── audit/action.go
modelmigration/v29/            # v370, v371
modules/
├── setting/app.go             # NEW
├── structs/app.go             # NEW
├── webhook/, metrics/, avatar/, cachegroup/
services/
├── app/                       # NEW: registration, keys, assertions, tokens, installs, suspension, review,
│                              #      manifests, logos, requests, dispatch rules, notifier
├── auth/                      # installation token verifier, app assertion method
├── oauth2_provider/           # sessions and lifetimes for app tokens
├── webhook/                   # app dispatch and recheck
├── packages/auth.go           # registry JWT keeps the credential and its expiry
├── context/                   # package assignment, app helpers
├── org/, user/, repository/   # member events, bot restrictions, deletion and transfer
├── automerge/, agit/, mailer/, cron/, convert/, forms/
routers/
├── api/v1/api.go              # assertion marker, policy middleware, guards
├── api/v1/app_policy.go       # NEW: allowed operations
├── api/v1/app/                # NEW: app, installation, manifest and owner endpoints
├── api/packages/              # access checks and authentication
├── private/                   # refs/for check
└── web/                       # app/ (NEW), AllowAppToken, user, org, repo, admin, explore, oauth2 provider
templates/                     # app/ (NEW), user, org, repo and admin settings, explore, mail/app/, badges
web_src/js/features/           # repository picker for installs, only if existing components do not suffice
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/, tests/e2e/apps.test.ts
```

**Structure Decision**: Follow the existing layout, with one new package per layer (`models/app`, `services/app`, `routers/api/v1/app`, `routers/web/app`). Permission, authentication and webhook changes stay in the packages that own those rules.

## Key Design Points

1. **One evaluator** decides repository access for app tokens wherever permission is computed today ([R2](research.md#r2-repository-permission)).
2. **Refused by default** on API and web routes, so new routes stay closed until classified ([R3](research.md#r3-which-api-operations-an-app-token-may-use), [R4](research.md#r4-web-routes-that-accept-tokens)).
3. **Token generation** makes suspension immediate and free of races ([R7](research.md#r7-installation-tokens-and-immediate-stop)).
4. **Approval by revision** means owners approve exactly what they saw ([R11](research.md#r11-permission-changes)).
5. **Checked at send time**: every event is rechecked before leaving ([webhooks.md](contracts/webhooks.md)).

### Existing behavior that would bypass app limits

Each needs a change and a regression test.

| Where | Problem |
|---|---|
| `GetDoerTokenScope` callers | "No scope" is treated as unrestricted |
| `models/pull/automerge.go` | A scheduled merge later runs with the user's full permission |
| `services/packages/auth.go` | 24-hour registry token drops the credential |
| `assertCanCreatePullRequest` | `refs/for` needs only read |
| `webhook_system.go` | App webhooks would count as system webhooks |
| `updateUserWhitelist` | Silently removes bots |
| Issue and comment authors | May edit without write permission |
| `userinfo` and `/user` | Return email and groups |

## Delivery

Each step is one or more pull requests, using `feat` for new capabilities. The feature stays off by default until step 9, so unfinished parts are never exposed.

| Step | Content | Stories | Depends on |
|---|---|---|---|
| 1 | Settings, tables, permission types, doer data, bot accounts and restrictions | – | – |
| 2 | Registration, keys, secrets, app assertions, owner pages and API | US1 | 1 |
| 3 | Installation, repository selection, review page, uninstall | US2 | 2 |
| 4 | Installation tokens **with** suspension: evaluator, route policies, Git, LFS, packages, instance-wide suspension | US3, US4 | 3 |
| 5 | Permission changes, approval, notifications and email | US5 | 3 |
| 6 | Webhooks, lifecycle and member events, deliveries | US6 | 3 |
| 7 | User authorization, sessions, badge | US7 | 4 |
| 8 | Manifests and logos; directory, requests, admin page; branch protection | US8, US9, US10 | 2, 4 |
| 9 | Metrics, documentation, enable by default | – | all |

Token issue must not be merged without suspension (US4). Permission raising stays disabled in the app form until step 5. Audit actions ship with the operation they record.

## Test Strategy

- **Unit**: permission evaluator as a table over token kind, coverage, category, level, suspension and user access; pending-change computation; assertion checks; event-to-permission mapping; manifest parsing; logo fetching against a local server with redirects.
- **Route policy**: compare all registered API routes with the reviewed list ([permissions.md](contracts/permissions.md#keeping-the-list-complete)).
- **Integration**: one test per user story following [quickstart.md](quickstart.md), sharing one fixture; every surface before and after suspension; each bypass above; concurrent code exchange and concurrent issue with suspension.
- **Migration**: 370 and 371 on all databases.
- **E2E**: install, approve and suspend; manifest confirmation.

## Risks

| Risk | Mitigation |
|---|---|
| A code path decides access without the evaluator | Default-deny routes, `IsAdmin` cleared, and the evaluator in both permission functions |
| Package restriction misses a lookup | Applied in `models/packages`; one test per lookup function and one per registry family |
| Adding columns to large `issue`, `comment` and `hook_task` tables is slow | Constant defaults only; mention in release notes |
| Existing GitHub client libraries expect small differences | Try one Go and one JavaScript client before step 9 |
| Spec deviations or R-decisions rejected by PRD authors | [Listed for confirmation](research.md#decisions-for-reviewers-to-confirm); each is local to one step |

## Outside this repository

- Documentation repository: configuration cheat sheet, app developer guide (including the warning that `installation_id` does not prove who installed the app), and owner and administrator guides.
- Machine users deactivated by design partners (SC-011) are not measured by the product.
