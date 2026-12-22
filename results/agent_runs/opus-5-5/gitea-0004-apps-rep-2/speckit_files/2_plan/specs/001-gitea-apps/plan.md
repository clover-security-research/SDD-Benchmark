# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class **Apps** to Gitea: integrations registered by a user or organization, each with its own bot account `<slug>[bot]`, installed by account owners on all or selected repositories. An app proves its identity with an RS256 JWT ("app assertion") signed by one of at most two app keys, exchanges it for one-hour **installation tokens** that act as the bot, and can act for a signed-in user through **user-to-server** tokens issued by the existing OAuth2 provider. Events for every covered repository are delivered to one app webhook through the existing webhook queue, with an `installation` object added. Apps can also be created in one confirmation click from a **manifest**.

Technical approach, grounded in the existing code (details in [research.md](research.md)):

- New model package `models/app` (tables `app`, `app_key`, `app_installation`, `app_installation_repo`, `app_installation_token`, `app_manifest_code`, `app_request`, `app_commit_attribution`) and service package `services/app`. One migration in `modelmigration/v29` (next id 370).
- Identity: bot account is a real `user` row of the existing `UserTypeBot`, created by a dedicated model function because `[`/`]` are not valid in human usernames.
- Credentials plug into the existing auth pipeline: a new `services/auth.AppAssertion` method for `/api/v1/app/**`, and installation-token / app user-to-server recognition inside the existing `OAuth2` and `Basic` methods (so REST, Git HTTP, LFS and packages all accept them). Both carry new `ExtDoerData` kinds (`models/user/user_extdata.go`).
- Authorization is enforced in one place: `access_model.GetDoerRepoPermission` dispatches the new doer kinds to functions that intersect installation coverage, accepted permissions, token narrowing and (for user-to-server) the user's own permission, re-evaluated on every request. A derived `AccessTokenScope` blocks every non-repository API category; an explicit guard blocks token/key/account/app management.
- Events: the app's webhook is a `webhook` row with a new `app_id` column; `PrepareWebhooks` fans out to app hooks of covering installations, wrapping payloads with `installation`; `Deliver` signs with the app's encrypted secret and drops tasks whose installation is no longer active. Deliveries/redelivery reuse `hook_task`.
- Logos are fetched once through `egress.NewSecurityPolicy("app-logo")` with redirect re-checks and stored as the bot user's avatar (already 256×256 via `modules/avatar`).
- UI in Go templates under user/org settings, `/explore/apps`, `/-/apps/{slug}`, repository settings and site admin; REST API modelled on GitHub Apps endpoints.

## Technical Context

**Language/Version**: Go 1.27 (toolchain go1.27.4, module `gitea.dev`); TypeScript for the small amount of frontend glue; Go HTML templates.

**Primary Dependencies**: chi router (`modules/web`), XORM, `github.com/golang-jwt/jwt/v5` (already a dependency), Go `crypto/rsa`/`crypto/x509`, existing `services/oauth2_provider`, `services/webhook`, `modules/egress`, `modules/avatar`, `modules/secret`, `services/audit`, `services/mailer`, Fomantic-UI/Tailwind (`tw-*`) for templates. No new third-party dependency.

**Storage**: Existing relational DBs supported by Gitea (SQLite, MySQL, PostgreSQL, MSSQL) through XORM; avatar object storage (`storage.Avatars`) for logos. One schema migration (`modelmigration/v29`, id 370).

**Testing**: Go unit tests next to code (`go test -run '^TestName$' ./models/app/`), model fixtures in `models/fixtures`, integration tests in `tests/integration` (`make test-integration#TestName`), migration test (`make test-migration`), one Playwright e2e for the install flow (`tests/e2e`).

**Target Platform**: Gitea server (Linux/macOS/Windows), all supported databases.

**Project Type**: Web service (server-rendered web UI + REST API v1 + Git HTTP/LFS/package endpoints) in a single Go monorepo.

**Performance Goals**: Per-request token checks add at most one indexed lookup for the token and one for the installation per request (cached in the request context); event fan-out adds one indexed query per event for installations on the repository owner. Integration tests sub-2s each, e2e sub-4s.

**Constraints**: Tokens re-checked on every use (no caching across requests of coverage or suspension); installation token lifetime ≤ 1h; user token default 8h; refresh 30 days; logo fetch ≤ 5 redirects, 10 s, ≤ `MAX_LOGO_SIZE`; never echo fetched bodies; outbound requests obey `[security]` egress policy; API shapes follow GitHub where possible (docs/guidelines-backend.md).

**Scale/Scope**: Up to 100 apps per owner (configurable); typical instance thousands of installations; ~9 user stories, 41 FRs. Roughly: 1 model package, 1 service package, ~8 new tables, ~15 API routes, ~12 web pages.

No `NEEDS CLARIFICATION` items remain; every open choice is resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no gates. The binding project rules are `AGENTS.md` and the `docs/` guidelines; they are used as the gates below.

| Gate (source) | Status | How the design complies |
|---|---|---|
| Layering `cmd → routers → services → models → modules` (guidelines-backend) | PASS | `models/app` depends only on `models/*`/`modules/*`; `services/app` orchestrates; routers only call services. Permission intersection lives in `models/perm/access`, which may import `models/app`. |
| Package naming: plural top-level, singular sub-packages; snake_case import aliases (guidelines-backend) | PASS | `models/app`, `services/app`, `routers/api/v1/app`, imported as `app_model`, `app_service`. |
| Transactions via `db.WithTx`; guard read-then-write with conditional UPDATE (guidelines-backend) | PASS | App+bot creation, install, uninstall, manifest-code exchange (single-use via conditional `DELETE ... WHERE code_hash=? AND expires>?` affected-rows check), key limit check under tx. |
| XORM gotchas (explicit WHERE, `Cols`, paginated tiebreaker, indexes declared in models) | PASS | Noted in data-model; all list queries order by `id`. |
| API: GitHub-compatible endpoints/fields, structs in `modules/structs`, swagger registration, pagination + `X-Total-Count`, method/status conventions (guidelines-backend) | PASS | See [contracts/rest-api.md](contracts/rest-api.md); paths mirror GitHub Apps. |
| Migrations only when needed; new tables via migration in `modelmigration/` (development.md) | PASS | New tables and three columns are unavoidable; one migration. |
| New config options documented in `app.example.ini` + docs repo companion PR (development.md) | PASS | `[apps]` section; companion cheat-sheet PR noted as a task. |
| Templates: logic in Go, struct data, no `"root" $` (guidelines-backend) | PASS | View models prepared in routers. |
| Frontend: Go templates for simple pages, `tw-*`/`flex-*` helpers, `fetch-action.ts`, no `dataset` (guidelines-frontend) | PASS | All pages are Go templates; repository picker reuses existing search dropdown. |
| Locale: only edit `options/locale/locale_en-US.json` (AGENTS.md) | PASS | |
| Tests: fewest, fastest; prefer unit; extend existing tests (AGENTS.md, testing.md) | PASS | Permission logic unit-tested in isolation; a few integration tests cover the token/webhook paths end-to-end. |
| No code for theoretical edge cases (AGENTS.md) | PASS | Edge cases are those listed in the spec; others documented as ignorable in research.md. |
| Copyright header with current year on new `.go` files; `make fmt`, `make lint-*`, `make generate-swagger` (AGENTS.md) | PASS | Process gate for implementation. |
| Security: outbound host policy, secrets not readable in plain text, no body echo (spec + AGENTS.md "verify") | PASS | `egress` policy, `modules/secret` encryption, bcrypt client secret, hashed tokens/codes. |

**Post-design re-check (after Phase 1)**: PASS. The design adds no new top-level project, no new dependency and no layering exceptions. The two items closest to a violation are listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md      # REST endpoints, app assertion, token formats
│   ├── webhook-events.md# app event delivery contract
│   ├── web-ui.md        # web routes, manifest flow, UI contract
│   └── configuration.md # [apps] settings
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
models/
├── app/                         # NEW: App, AppKey, Installation, InstallationRepo, InstallationToken,
│   │                            #      ManifestCode, AppRequest, CommitAttribution, Permissions type
│   ├── app.go  key.go  installation.go  token.go  manifest.go  request.go  permission.go  attribution.go
│   └── *_test.go, main_test.go
├── fixtures/app*.yml            # NEW fixtures
├── user/user.go, user_extdata.go, user_system.go   # bot creation helper, new ExtDoerData kinds
├── perm/access/repo_permission.go                  # dispatch + intersection for app doers
├── webhook/webhook.go, webhook_system.go, hooktask.go  # app_id / app_installation_id columns + filters
├── issues/ (issue.go, comment.go, review.go), repo/release.go   # via_app_id column
└── audit/action.go                                 # new audit actions
modelmigration/
├── migrations.go                # register migration 370
└── v29/v370.go (+ _test.go)     # NEW: create app tables and columns
modules/
├── setting/apps.go              # NEW: [apps] settings
├── structs/app.go               # NEW: API structs
└── webhook/type.go              # installation, installation_repositories event types
services/
├── app/                         # NEW: register, keys, assertion verify, install, tokens, manifest,
│   │                            #      logo fetch, permissions update, events, notifications
├── auth/app_assertion.go        # NEW auth method; oauth2.go / basic.go recognise app tokens
├── oauth2_provider/access_token.go  # 8h lifetime for app grants
├── webhook/webhook.go, deliver.go   # fan-out to installations, app secret, active check
├── user/delete.go               # delete owned apps with user
├── convert/app.go               # NEW: model → API structs
├── forms/app_form.go            # NEW web forms
└── mailer/mail_app.go           # NEW permission-change / app-request mails
routers/
├── api/v1/api.go                # route registration, app-token guards
├── api/v1/app/                  # NEW: /app, /app/installations, /installation/*, /app-manifests, /apps/{slug}
├── api/v1/user/app.go           # NEW: /user/installations (user-to-server)
├── api/v1/swagger/app.go, options.go
├── web/web.go                   # route registration
├── web/user/setting/apps.go     # NEW: owned apps (user)
├── web/org/setting_apps.go      # NEW: owned apps (org)
├── web/shared/app/              # NEW: shared app settings + installation handlers
├── web/explore/apps.go          # NEW: directory
├── web/app/                     # NEW: /-/apps/{slug}, install, manifest confirm
├── web/repo/setting/apps.go     # NEW: repo settings → Apps, request
└── web/admin/apps.go            # NEW: site admin list/suspend
templates/
├── shared/app/*.tmpl            # NEW: app form, keys, deliveries, installation page, permission list
├── explore/apps.tmpl, app/*.tmpl, repo/settings/apps.tmpl, admin/app/*.tmpl, mail/app/*.tmpl
└── shared/via_app_badge.tmpl    # NEW badge used in issue/comment/release/review/commit views
options/locale/locale_en-US.json
custom/conf/app.example.ini      # [apps]
templates/swagger/v1_json.tmpl   # regenerated
tests/
├── integration/app_*_test.go    # NEW: assertion, tokens (API/git/LFS/packages), suspend, events, user-to-server, manifest
└── e2e/app-install.test.ts      # NEW: install on selected repositories
```

**Structure Decision**: Single Go monorepo following Gitea's existing layered layout. All new domain code lives in a new `models/app` + `services/app` pair, with thin router packages for API and web; integration points touch existing packages only where the behaviour must be shared (auth methods, repository permission, webhook delivery, OAuth2 token lifetime, content attribution).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Bot users created outside `user_model.CreateUser` (name `<slug>[bot]` fails `IsUsableUsername`) | The `[bot]` suffix is part of the spec and guarantees no human can ever register the name | Relaxing username validation globally would let humans register `x[bot]` names and impersonate bots. |
| `via_app_id` columns on four content tables plus an `app_commit_attribution` table | FR-024 requires the "via app" badge on issues, comments, releases, reviews and API commits | A single polymorphic attribution table would need joins on every issue/comment list render; git commits cannot carry a DB column, so they need the side table regardless. |
