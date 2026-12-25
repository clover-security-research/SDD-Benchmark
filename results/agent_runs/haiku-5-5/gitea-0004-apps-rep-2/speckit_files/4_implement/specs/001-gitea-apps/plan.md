# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` (directory name only; no git branch exists yet) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions and their evidence are in
[research.md](research.md). Open items for owners are listed at its end.

## Summary

Gitea Apps replace personal-access-token machine users with installable integrations that
have their own bot account. An app signs a short-lived JWT with its private key to list its
installations and mint one-hour installation tokens. Those tokens authenticate through the
same surfaces as personal access tokens (REST, Git over HTTP, LFS, packages) and are checked
against the database on every request, so suspension and revocation take effect at once.
Apps can also act for a user through the existing OAuth2 authorization-code flow, limited to
repositories both the user and an installation can see. One event stream per app is delivered
through the existing webhook queue, with an installation identifier on each delivery.

The technical approach reuses existing Gitea mechanisms: the `UserTypeBot` user type, the
deploy-key credential path in permission resolution, the OAuth2 application and grant
tables, the webhook queue and its history, the egress policy for outbound fetches, and the
audit and notification systems. New persistence is limited to the app, key, installation,
token, manifest-code and check-run tables plus one column on `hook_task`.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27`, toolchain `go1.27.4`); TypeScript for
interactive pages only

**Primary Dependencies**: chi (routing), XORM (ORM), `github.com/golang-jwt/jwt/v5` (app
JWTs, already a dependency), `golang.org/x/image` (logo resizing, already used by
`modules/avatar`), Go HTML templates, Vue 3 and Tailwind CSS for interactive UI

**Storage**: relational database through XORM (SQLite by default; MySQL, PostgreSQL and
MSSQL supported). Schema changes are migrations in `modelmigration/v29/` (IDs 370 and up).
Logos are stored with the instance's existing avatar storage.

**Testing**: `go test` unit tests next to the code (`make test-backend`); integration tests
in `tests/integration/` (`make test-integration#TestName`); migration tests
(`make test-migration`); Vitest for TypeScript (`pnpm exec vitest`); Playwright e2e in
`tests/e2e/` (`GITEA_TEST_E2E_FLAGS=... make test-e2e`)

**Target Platform**: Linux server, plus the platforms Gitea already builds for

**Project Type**: web application: server-rendered pages with Vue islands, a REST API under
`/api/v1`, and the Git, LFS and package surfaces

**Performance Goals**: an installation-token request adds one indexed lookup that joins the
installation and app state; no cache, so revocation is immediate (R4). Event fan-out adds one
indexed query per repository event, bounded by the installations of the repository's owner.
Logo fetch is bounded by 10 seconds and 1 MB (FR-031).

**Constraints**: suspension, uninstall and key deletion take effect at the next request
(FR-004, FR-015, FR-016); app JWTs are valid at most 10 minutes with 60 seconds of skew
(FR-006); private keys are never stored (FR-030); logos go through the egress policy
(FR-031, R11); existing OAuth2 applications, deploy keys, personal access tokens and
repository webhooks are unchanged (A-14); the API follows the GitHub API conventions in
`docs/guidelines-backend.md`

**Scale/Scope**: up to 100 apps per owner (configurable); two active keys per app; 12
subscribable events; 8 permission categories with 3 levels; about 7 new tables and 1 changed
table; new pages for registration, installation, manifest confirmation, app settings, and an
admin surface

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified
principles, so no constitutional gate can be evaluated. The project rules that apply are
`AGENTS.md` and the guides in `docs/`. They are checked below.

| Rule | Status | Note |
|---|---|---|
| Read the area guides before designing (`guidelines-backend.md`, `guidelines-frontend.md`, `testing.md`, `development.md`) | PASS | Read for this plan; the tasks phase must reread them before code |
| Check prior art before designing | PASS with gap | GitHub Apps checked (R-prior art). GitLab not checked: open item |
| Avoid migrations unless a workaround is the alternative | JUSTIFIED | New tables are required by the spec (see Complexity Tracking) |
| Use `db.WithTx` for operations that must roll back together | PLANNED | Installation creation with its selection, manifest confirmation, key deletion |
| Each new config option goes into `app.example.ini` and the cheat-sheet companion PR | PLANNED | `[apps]` section |
| Swagger updated for API changes, `make generate-swagger` | PLANNED | Every new route |
| Audit events for app, key, installation and token changes | PLANNED | FR-036 list |
| No new `go.mod` dependency | PASS | `golang-jwt/jwt/v5` and `golang.org/x/image` are already present |
| Templates: Go structs prepared in Go, templates render | PLANNED | Per `guidelines-backend.md` |
| Sizes written as multiplications (`64 * 1024`) | PLANNED | Logo and response size limits |
| Errors name the function they are in | PLANNED | Applies to all new Go code |
| Copyright headers with the current year for new `.go` files | PLANNED | 2026 |
| Locales: only `options/locale/locale_en-US.json` | PLANNED | UI strings |
| TS: `!` over `?.`/`??` when a value always exists | PLANNED | Interactive pages |
| Tests: fewest, fastest; unit preferred; integration under 2 s | PLANNED | Per `docs/testing.md` |

**Initial gate result**: PASS, with one justified complexity (migrations) and one open item
(GitLab prior art).

**Post-design re-check**: PASS. The Phase 1 artifacts add no new gate violations. The open
items are recorded in research.md and do not block the tasks phase.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0: decisions, alternatives and open items
├── data-model.md        # Phase 1: entities, rules, indexes, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md          # App-level and installation endpoints, auth per surface
│   ├── manifest-flow.md     # Create-on-Gitea steps, fields, logo rules
│   └── webhook-deliveries.md # Delivery rules, payload, redelivery
├── checklists/          # Existing
└── tasks.md             # Not created by this step (run /speckit-tasks)
```

### Source Code (repository root)

Paths are real. **NEW** marks files or packages to create; **CHANGED** marks existing files
that gain code.

```text
models/
├── app/                          NEW  app, app key, installation, installation repository,
│   ├── app.go                         installation token, manifest code, user authorization,
│   ├── app_key.go                     check run; slug and permission rules; tests beside each
│   ├── installation.go
│   ├── installation_token.go
│   ├── manifest_code.go
│   ├── check_run.go
│   └── main_test.go
├── audit/action.go               CHANGED  define() entries for app, key, installation, token
├── activities/notification.go    CHANGED  notification source for app installations
├── auth/oauth2.go                CHANGED  app_id link on oauth2_application
├── perm/access/repo_permission.go CHANGED  installation-token and user-token branches in
│                                          GetDoerRepoPermission
├── repo/                         CHANGED  DoerTokenAllowsRepo honours narrowed repository lists
├── user/user.go                  CHANGED  bot login rule allows brackets for UserTypeBot only
├── user/user_extdata.go          CHANGED  credential kind for installation tokens and app identity
├── user/user_system.go           CHANGED  constructors for installation-token users
└── webhook/hooktask.go           CHANGED  installation_id column

modelmigration/v29/
├── v370.go                       NEW  app tables and oauth2_application.app_id
├── v370_test.go                  NEW  upgrade test
└── v371.go                       NEW  hook_task.installation_id

modules/
├── setting/app.go                NEW  [apps] section: ENABLED, user registration, token lifetimes,
│                                      per-owner limit, logo size
├── structs/app.go                NEW  request and response structs for the API
└── webhook/type.go               CHANGED  lifecycle event types for installations

services/
├── app/                          NEW  registration, keys, installation and selection changes,
│   ├── app.go                         token issuance and revocation, manifest confirmation and
│   ├── installation.go                exchange, logo fetching, change detection, notifications,
│   ├── token.go                       installation coverage helper; tests beside each
│   ├── manifest.go
│   ├── logo.go
│   └── main_test.go
├── auth/app_jwt.go               NEW  auth method for app-level routes (JWT with app key)
├── auth/app_token.go             NEW  auth method for installation tokens
├── auth/oauth2.go                CHANGED  app identity carried on user tokens
├── audit/                        CHANGED  record new events with the message templates
├── mailer/mail_app.go            NEW  permission-change and repository-request emails
├── notify/                       (no change) notifier interface used as is
└── webhook/webhook.go            CHANGED  PrepareWebhooks adds app fan-out and lifecycle events
    webhook/deliver.go            CHANGED  app URL and secret; installation object in payloads

routers/
├── api/v1/app/                   NEW  app-level endpoints, installation management, token
│                                      endpoints; swagger comments on each route
├── api/v1/api.go                 CHANGED  mount app routes; buildAuthGroup adds app token
├── api/v1/swagger/app.go         NEW  registration of response and body definitions
├── api/packages/api.go           CHANGED  installation token accepted on package routes
├── web/web.go                    CHANGED  web auth group: installation token before Basic
├── web/app/                      NEW  manifest submit, confirmation, code exchange, install
│                                      page, public app directory, app settings pages
├── web/auth/oauth2_provider.go   CHANGED  app-aware user token lifetimes and grant checks
├── web/user/setting/apps.go      NEW  user-owned apps and installations
├── web/org/setting_apps.go       NEW  organization-owned apps and installations
├── web/admin/apps.go             NEW  instance-wide suspension and listing
└── web/repo/app.go               NEW  repository Apps tab and install requests

templates/
├── app/                          NEW  confirmation, install, directory, app settings, errors
├── user/settings/apps*.tmpl      NEW  user settings pages (prior art: applications_oauth2*.tmpl)
├── org/settings/apps*.tmpl       NEW  organization settings pages
├── admin/apps*.tmpl              NEW  site administration
├── repo/settings/apps*.tmpl      NEW  repository Apps tab
└── mail/app/*.tmpl               NEW  email bodies for notifications

web_src/js/features/app-*.ts      NEW  only where a page needs client behavior (copying keys,
web_src/css/                           confirmation toggles); styles use tw-* utilities

custom/conf/app.example.ini       CHANGED  [apps] section (companion docs PR is separate)

tests/integration/app_*_test.go   NEW  install, token, suspension, fan-out, manifest flows
tests/e2e/apps.test.ts            NEW  install and manifest happy paths
```

**Structure Decision**: a single Go application with server-rendered pages and a REST API,
following the layered dependency rule (`cmd → routers → services → models → modules`).
Business logic lives in `services/app`, persistence in `models/app`, and HTTP in
`routers/`. The new code does not add a service or a process: app-level and installation
requests use the same server. Templates follow the existing settings pages. Vue is used
only where a page needs client behavior that Go templates cannot give. New dependencies
are not needed.

## Design decisions

The decisions behind this structure are in [research.md](research.md). The ones that change
behavior or need review are:

- **Bot account**: a `UserTypeBot` user named `<slug>[bot]`. The login character rule is
  relaxed for bot rows only (R1).
- **App client credentials**: reuse one `oauth2_application` row per app, so the existing
  authorization-code flow and its tests apply (R2).
- **Installation tokens**: opaque, hashed, checked per request, no cache (R4).
- **Effective permissions**: the app's permissions intersected with what the owner approved.
  Added permissions need owner acceptance (R5). **Needs product confirmation.**
- **Deliveries**: the existing hook queue with an installation ID per task. One stream per
  app (R9).
- **Logos**: the existing egress policy, unchanged. Private-network logos are refused unless
  the administrator adds them to `[security] ALLOWED_HOST_LIST` (R11). This differs from
  assumption A-7. **Needs product and security confirmation.**
- **Check runs**: a new table, matched to required checks by name (R12).

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Migrations (`docs/development.md`: avoid unless a workaround is the alternative) | The spec requires new persistent entities (apps, keys, installations, tokens, manifest codes, check runs) and one column on `hook_task` for installation-scoped deliveries | Storing apps in existing tables would overload OAuth2 applications and webhooks, and would break A-14 compatibility; a JSON blob in an existing table would make the per-request token check and the per-event fan-out lookup slower and unindexed |
| Relaxed login rule for `UserTypeBot` | `<slug>[bot]` is the name the spec requires (FR-005, A-1); brackets are not legal for people | A different bot name (`<slug>-bot`) would collide with real usernames and break the spec's naming |
| New auth method for app JWTs | App-level routes must accept only app-key-signed requests (FR-006); the existing `HTTPSign` is SSH-key based and has no app identity or 10-minute window | Reusing `HTTPSign` or Basic auth would accept credentials the spec forbids on those routes |
| Per-request installation check without cache | Suspension and revocation must refuse the next request (FR-011, FR-015, SC-003) | Caching installation state would delay revocation by the cache lifetime, which SC-003 does not allow |
