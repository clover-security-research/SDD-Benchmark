# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Apps are registered by a user or an organization, get a bot account (`<slug>[bot]`), are installed by account owners on all or selected repositories, authenticate with an RS256 assertion and one-hour installation tokens, can act for a signed-in user through the existing OAuth2 provider, and receive one webhook stream.

The technical approach reuses what the repository already has and adds one new credential kind to it:

- **Identity**: the bot is an ordinary `user` row of the existing `UserTypeBot`. The app's client credentials are an `oauth2_application` row and its webhook is a `webhook` row, both owned by the bot user, so they never show up in anybody's settings and need no schema change.
- **Credentials**: a new `ExtDoerData` kind (`models/user/user_extdata.go`) carries the app credential on the doer, the same way Actions tasks, deploy tokens and access tokens are carried today. It therefore travels unchanged through the API, Git over HTTP, the git hooks, LFS and the package registry.
- **Authorization** is enforced in three independent layers, each of which refuses on its own:
  1. repository permission: `access_model.GetDoerRepoPermission` and `GetIndividualUserRepoPermission` compute app permissions from the database on every call (coverage, suspension, approved permissions, and for user tokens the minimum with the user's own permission);
  2. token scope: the app doer reports a derived `AccessTokenScope`, so every existing `tokenRequiresScopes` / `CheckRepoScopedToken` / package scope check applies, and it is treated like a public-only token outside its installations;
  3. route allowlist: API routes are refused for app credentials unless they are listed with an app permission category (default deny), and web routes accept app credentials only where they opt in (Git HTTP, LFS, OIDC userinfo).
- **Events**: one more block in `services/webhook.PrepareWebhooks` fans an event out to the apps whose installation covers the repository and can read the event's category. Delivery, signing, allowed hosts, history and redelivery are the existing webhook pipeline.
- **Outgoing logo fetches** go through `modules/egress` (`NewSecurityPolicy`), which checks the address actually dialed on every hop.

Design decisions and their evidence are in [research.md](research.md); tables in [data-model.md](data-model.md); external interfaces in [contracts/](contracts/); validation in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4); TypeScript and Go HTML templates for the UI

**Primary Dependencies**: chi v5 through `modules/web`, XORM, `github.com/golang-jwt/jwt/v5`, `golang.org/x/image` (all already in `go.mod`; no new dependency). Fomantic/Tailwind (`tw-*`) on the frontend, no Vue component needed

**Storage**: the instance database (SQLite, MySQL, PostgreSQL, MSSQL) through `models/db`; 7 new tables and 4 new columns, added by migrations in `modelmigration/v29` starting at ID 370. App logos are stored as the bot user's avatar in `storage.Avatars`

**Testing**: Go unit tests next to the code (`unittest.PrepareTestDatabase`), integration tests in `tests/integration`, migration tests with `modelmigration/migrationtest`, one Playwright e2e test in `tests/e2e`

**Target Platform**: the single Gitea server binary, all supported databases

**Project Type**: web service (server-rendered web UI, REST API v1, Git/LFS/package endpoints)

**Performance Goals**: checking an installation token costs a constant number of indexed lookups per request (token by hash, installation, app, one coverage row); no per-request scan over installations or repositories. Event fan-out adds one indexed query per event when no app is installed on the owner

**Constraints**: every use of a credential is checked against current state (FR-022, FR-033), so no positive caching of token validity across requests. Installation tokens live at most one hour, assertions at most ten minutes. No server-side request leaves through anything but an egress-policy transport. `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger` must pass

**Scale/Scope**: 58 functional requirements in 10 user stories; about 20 new settings/install/admin pages and partials, 9 REST endpoints, 3 migrations. Sized for apps with thousands of installations and accounts with thousands of repositories

No item is left as NEEDS CLARIFICATION; the open points of the spec were resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The binding rules for this repository are `AGENTS.md` and the guides in `docs/`; they are used as the gates here.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`) | PASS | `models/app` imports `models/repo`, `models/user`, `models/organization` only. `models/perm/access` and `models/git` import `models/app`, as they already import `models/deploykey` and `models/actions`. `models/repo` and `models/user` do not import it; they see app doers through `ExtDoerData` and table names only |
| Subpackages singular, snake_case import alias | PASS | `models/app` (`app_model`), `services/app` (`app_service`) |
| Avoid migrations unless the alternative is a workaround (`docs/development.md`) | PASS, justified | New entities need tables. Existing tables are reused for the bot, client credentials, grants, webhook and deliveries; only `issue`, `comment`, `release` (badge) and `notification` (non-repository notifications) get one column each |
| API follows GitHub where possible, swagger documented, structs in `modules/structs` | PASS | Endpoint paths, bodies and status codes follow GitHub Apps ([contracts/rest-api.md](contracts/rest-api.md)); deviations are listed there |
| Check prior art in GitHub and GitLab (`AGENTS.md`) | PASS | [research.md](research.md) section 1 |
| No code for theoretical edge cases; ask or comment | PASS | Each edge case handled is one the spec lists. Limits that were not built are listed under "Known limits" in [research.md](research.md) |
| No new dependency without justification | PASS | none added |
| Config options also go to `custom/conf/app.example.ini` and the docs repository | PASS | `[apps]` section; the companion docs PR is a deliverable outside this repository |
| Fewest, fastest tests; unit tests where logic is isolated | PASS | Permission arithmetic, assertion validation, logo processing and manifest validation are unit tested; one integration test file per credential surface; one e2e test for the install flow |
| Only `locale_en-US.json`; copyright year on new `.go` files; `Assisted-by` trailer | PASS | conventions for the implementation step |

**Post-design re-check (after Phase 1)**: PASS. The design added no package that breaks the dependency direction and no dependency. The one structural addition beyond new packages is the API route allowlist for app credentials; it is recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── permissions.md
│   ├── webhook-events.md
│   ├── manifest.md
│   └── web-routes.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modelmigration/
├── migrations.go                     # register 370..372
└── v29/                              # v370 app tables, v371 via_app_id columns, v372 notification.source_id

models/
├── app/                              # NEW: app, key, installation, installation repos, token, manifest code, request,
│                                     #      permission and event types, coverage conditions
├── user/user_extdata.go              # new ExtDoerData kind for app credentials; scope/public-only accessors generalized
├── user/user_system.go               # GetDoerPermissionUser decodes the new kind
├── user/user.go                      # creation of `<slug>[bot]` users
├── perm/access/repo_permission.go    # app permission computation and dispatch
├── repo/repo_list.go                 # DoerTokenAllowsRepo / DoerTokenRepoCond know covered repositories
├── git/protected_branch.go           # allowlist candidates, validation, write-permission floor, bypass list cleanup
├── activities/notification.go        # two new notification sources
├── activities/statistic.go           # app counters
├── audit/action.go                   # new actions
└── issues/, repo/release.go          # via_app_id

modules/
├── setting/apps.go                   # NEW: [apps]
├── structs/app.go                    # NEW: API structs; structs/hook.go gets installation and member payloads
├── avatar/                           # logo processing (always decode, 256x256, re-encode)
├── webhook/type.go                   # installation, installation_repositories, member event types
└── metrics/collector.go              # gauges

services/
├── app/                              # NEW: register/update/delete, keys, install/suspend/uninstall, permission requests,
│                                     #      assertion validation, token issue, credential resolution, logo fetch,
│                                     #      manifest, notifications to owners, cleanup
├── auth/app_token.go                 # NEW: auth method for installation tokens and app user tokens
├── auth/oauth2.go, basic.go          # refuse app credentials on the generic methods
├── oauth2_provider/                  # `app` claim, app lifetimes
├── webhook/                          # app fan-out, lifecycle events, redelivery guard
├── packages/auth.go                  # carry the app credential in package tokens
├── context/package.go                # package access for app doers
├── cron/                             # cleanup task
├── mailer/                           # permission-change mail
├── user/, org/, repository/          # deletion, transfer and collaborator hooks
└── uinotification/                   # in-app notifications

routers/
├── api/v1/api.go                     # auth group, app credential gate, new routes
├── api/v1/app/                       # NEW: /app, /installation, /user/installations, /app-manifests handlers
├── api/v1/swagger/                   # responses and options
├── api/packages/                     # auth and access for app doers
├── web/web.go                        # routes, AllowAppToken
├── web/shared/app/                   # NEW: owner-side handlers shared by user and org settings
├── web/app/                          # NEW: app page, install, manifest
├── web/explore/app.go                # NEW: App directory
├── web/admin/apps.go                 # NEW
├── web/repo/setting/                 # repository "Apps" page, branch protection candidates
├── web/auth/oauth2_provider.go       # consent screen and token lifetimes for apps
└── private/                          # no new code; hooks receive the credential through ExtDoerData

templates/
├── shared/app/, app/, explore/apps.tmpl, admin/app/, repo/settings/apps.tmpl
├── user/settings/, org/settings/     # navbar entries, wrappers
├── mail/app/                         # NEW
└── swagger/                          # regenerated

web_src/js/features/                  # repository picker for the install page (reuses SearchRepoBox)
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/app_*_test.go
└── e2e/app-install.test.ts
```

**Structure Decision**: the existing layered layout of the repository is kept. All new domain code lives in two new packages, `models/app` and `services/app`, plus thin routers; everything else is a small, named extension point in an existing file. No new top-level directory.

## Design

### 1. Entities and reuse

| Spec entity | Stored as |
|---|---|
| App | `app` row |
| Bot account | `user` row, `type = UserTypeBot`, name `<slug>[bot]`, `prohibit_login`, `max_repo_creation = 0`; referenced by `app.bot_user_id` |
| Client credentials, callback addresses | `oauth2_application` row with `uid = bot user`, referenced by `app.oauth2_application_id`; the secret is stored hashed as today |
| Webhook address, secret, on/off, subscribed events | `webhook` row with `owner_id = bot user`, referenced by `app.webhook_id` |
| Logo | the bot user's custom avatar |
| App key | `app_key` row (public key and fingerprint only) |
| Installation, selected repository | `app_installation`, `app_installation_repo` |
| Installation token | `app_installation_token` (hash only) |
| User authorization | `oauth2_grant` of the app's `oauth2_application` |
| Manifest code | `app_manifest_code` (hash of the code, credentials encrypted with a key derived from the code) |
| Delivery | `hook_task` of the app's webhook |
| App request | `app_request` |

The bot owns nothing a repository owner's event fan-out or settings pages look at, so the reused rows are invisible outside the app's own pages. Full field lists and rules are in [data-model.md](data-model.md).

### 2. Credential kinds

One `ExtDoerData` implementation with three kinds:

| Kind | Presented as | Doer | Accepted on |
|---|---|---|---|
| assertion | `Authorization: Bearer <RS256 JWT>` | the bot user | only `/api/v1/app` and below |
| installation | `gat_…` token, as bearer token or basic-auth password | the bot user | REST API (allowlisted routes), Git HTTP, LFS, package registry |
| user | OAuth2 access token carrying the `app` claim | the authorizing user, never as site admin | REST API (allowlisted routes), Git HTTP, LFS, package registry, OIDC userinfo |

- The encoded form (`app-installation:<token id>|<scope>`, `app-user:<app id>:<grant id>|<scope>`) is what `GITEA_PUSHER_EXT_DOER_DATA`, LFS claims, package tokens and the audit log's `actor_credential` already carry for other credentials.
- `services/auth.AppToken` is a new auth method added to the API and package auth groups and, behind a new `webAuth.AllowAppToken` flag, to Git HTTP, LFS and `/login/oauth/userinfo`. The generic `OAuth2` and `Basic` methods refuse tokens with the `app` claim and never look at `gat_` tokens, so app credentials do not work on other web routes that accept tokens (attachments, feeds, raw files).
- Assertions are verified by the `/api/v1/app` route group itself. Anywhere else they fail as unknown bearer tokens.
- Every verification checks: feature enabled, app exists and is not suspended, and per kind the key / token row and installation state / grant and user state. Nothing about validity is cached between requests.

### 3. Permission computation

`getAppDoerRepoPermission` in `models/perm/access` is called first thing by both `GetDoerRepoPermission` and `GetIndividualUserRepoPermission`, so the roughly 160 existing references to the two functions are covered without touching them.

```text
covered(repo)   = installation active, repo owned by the installation's account,
                  repo in the installation's current selection, repo in the token's fixed set
floor           = anonymous permission on the repo, capped at read
installation    : covered → floor raised per unit to the token's permission; else floor
user            : covered → floor raised per unit to min(user's own permission, min(approved, declared)); else floor
```

- The token's permissions are fixed at issue as `min(approved, declared)`, narrowed by the request. The user kind has no stored permissions and is computed from current state.
- The access mode never reaches admin, so repository settings, hooks, keys and collaborators stay out of reach by construction.
- Category to unit mapping, scope derivation and the account-wide rules for packages and organization members are in [contracts/permissions.md](contracts/permissions.md).
- `DoerTokenAllowsRepo`, `DoerTokenRepoCond`, `DoerTokenAllowsOwner`, `IsPublicOnlyDoer` and `DoerIsSiteAdminFullAccess` are generalized so an app doer is treated as public-only plus its covered repositories and installed accounts. A site administrator's user token is not an administrator.

### 4. Route gate

`routers/api/v1` gets one `AfterRouting` middleware that runs for app doers only. It looks up the matched chi route pattern and method in a table (`pattern, method → category, level` or a special marker such as "assertion only", "installation token only", "user token only") and refuses anything not listed. A unit test asserts that every table entry matches a registered route, so the table cannot silently drift.

### 5. Events

- `PrepareWebhooks` gains a fourth source after repository, owner and system hooks: active installations of non-suspended apps on the repository's owner that cover the repository. For each, the event is mapped to its app event and category; if the app subscribed to it and `min(approved, declared)` gives read, a `hook_task` for the app's webhook is created with the payload plus an `installation` object.
- Lifecycle events are sent by `services/app` directly, bypassing the subscription check but not the webhook on/off switch.
- A new notifier method reports collaborator changes for the `member` event.
- Redelivery re-checks the installation and coverage from the stored payload before replaying.

Details in [contracts/webhook-events.md](contracts/webhook-events.md).

### 6. Web flows

Routes, required roles and the cross-origin rules for the manifest entry point are in [contracts/web-routes.md](contracts/web-routes.md) and [contracts/manifest.md](contracts/manifest.md). Owner-side handlers are written once in `routers/web/shared/app` and mounted for user and organization settings, following `OAuth2CommonHandlers`.

### 7. Delivery order

Each step is independently testable and maps to the spec's priorities.

| Step | Stories | Content |
|---|---|---|
| 1 | US1 | settings, migrations 370, models, registration, bot, keys, logo upload, owner pages, audit |
| 2 | US2 | App directory, app page, install flow, installation pages, repository "Apps" page and requests |
| 3 | US3, US4 | assertion auth, `/app` endpoints, token issue, credential on all surfaces, permission computation, route gate, suspend/uninstall, cleanup cron |
| 4 | US5 | fan-out, lifecycle events, `member` event, deliveries page, redelivery |
| 5 | US6 | approved vs declared permissions, notifications (migration 372), mail, Accept |
| 6 | US7 | OAuth2 provider changes, user kind, `/user/installations`, badge (migration 371) |
| 7 | US8 | manifest entry, confirmation, logo fetch, conversion endpoint |
| 8 | US9 | branch protection allowlists, statuses permission |
| 9 | US10 | admin page, instance suspension, metrics, docs companion PR |

### 8. Points to verify while implementing

These were not confirmed during planning and must be checked before the code that relies on them is written.

- That `chi.RouteContext(...).RoutePattern()` returns the full pattern for every API route, including `PathGroup` routes, and how registered routes can be enumerated for the allowlist test (`routers/common/blockexpensive.go` already relies on the pattern).
- That a user name with brackets works in profile URLs, avatar links and templates. Mentions of `@slug[bot]` are not expected to resolve.
- That `max_repo_creation = 0` also blocks administrator-driven repository creation and transfers for a bot; otherwise add an explicit refusal.
- That no code path persists `ctx.Doer` with all columns, since the user kind clears `IsAdmin` on the request-local value.
- Code that compares `Permission.AccessMode` directly instead of using the unit helpers, because app permissions set every unit explicitly.
- How `modules/egress` treats targets when an outgoing proxy is configured; the logo fetcher calls `CheckHostIPs` before every hop for that case.
- GitHub's behaviour was taken from its public documentation as known at planning time and was not re-fetched.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. One addition is recorded because it is a second mechanism next to an existing one:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Route allowlist for app credentials in `routers/api/v1` | FR-021 requires that everything outside the app permission categories is refused. Token scope categories are too coarse: `write:repository` also covers creating, deleting and configuring repositories | Relying on derived token scopes and repository permissions alone leaves every current and future non-repository route under `repository`, `organization` and `package` scopes reachable; a default-deny table fails closed when routes are added |
| One column on each of `issue`, `comment`, `release` | FR-035 badge must survive the request that created the content | A side table needs a second batched lookup on every issue, comment and release list for a value that is almost always empty |
