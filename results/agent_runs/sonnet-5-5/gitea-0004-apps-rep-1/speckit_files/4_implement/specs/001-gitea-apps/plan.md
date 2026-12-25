# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Add registered, installable integrations ("apps") to Gitea. An app has its own bot account (`<slug>[bot]`, `UserTypeBot`), RS256 key pairs for app JWTs, and one webhook stream. Org owners install it with a repository selection. The app exchanges a JWT for a one-hour installation token that acts as the bot, or uses the existing OAuth2 authorization-code flow to act for a user with the lesser of installation and user rights.

The approach reuses the **deploy-key token** pattern. A prefixed random token is stored as a SHA-256 hash, and an auth `Method` returns a system doer whose repo permission is computed in `models/perm/access`. Installation tokens and user tokens are checked against the database on every request, so suspension, uninstall and selection changes take effect immediately (FR-012, SC-004). Apps reuse the existing OAuth2 provider, webhook delivery queue and `HookTask`, egress policy, avatar storage, audit log and notifications. All details are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`), TypeScript/Vue 3 for the frontend, Go HTML templates

**Primary Dependencies**: chi router, XORM, `golang-jwt/jwt/v5` (already in `go.mod`), the existing OAuth2 provider (`services/oauth2_provider`), `services/webhook`, `modules/egress`, `services/audit`

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM. New tables are registered in `models/` and created by a `modelmigration/v29` migration. Logos are stored through the avatar storage (`storage.Avatars`).

**Testing**: Go unit tests next to code, integration tests in `tests/integration/`, migration test, one Playwright e2e for the install flow (see `docs/testing.md`)

**Target Platform**: Linux, macOS and Windows server builds of Gitea, using existing deployment options

**Project Type**: web service, a single Go monolith with embedded frontend

**Performance Goals**: Token verification is one indexed hash lookup plus one installation and app state check per request. Suspension is effective within 5 seconds (SC-004). That is satisfied by having no token-validity cache at all.

**Constraints**: Installation tokens last at most 1 hour and user tokens 8 hours. Tokens are stored only as hashes and the private key is shown once. Logo fetches follow `[security] ALLOWED_HOST_LIST`, with 10 s timeout, 5 redirects and 1 MB. Existing OAuth2 apps, PATs and machine users must not change (FR-038).

**Scale/Scope**: Up to 100 apps per owner by default, up to 2 keys per app, and installations per account bounded only by the number of public apps. No NEEDS CLARIFICATION items remain.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so the repository defines no ratified principles and there are no gates to fail. `AGENTS.md` and `docs/guidelines-*.md` act as the governing rules, and the plan was checked against them:

| Rule | Status |
|------|--------|
| Dependency direction `cmd → routers → services → models → modules` | Pass: see structure below |
| Avoid migrations unless needed | Pass: new tables are required, so one additive migration is used and no existing table is altered |
| Config options documented in `custom/conf/app.example.ini` | Planned, see tasks |
| API changes need `make generate-swagger` | Planned |
| Audit log records security-relevant events | Planned (FR-037) |
| Fewest, fastest tests, unit tests preferred | Planned, see [quickstart.md](quickstart.md) |
| Locale edits only in `locale_en-US.json` | Planned |
| No theoretical edge-case code | Pass: only spec edge cases are handled |

Post-design re-check: no violations, so the Complexity Tracking table is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md
│   ├── management-api.md
│   ├── manifest.md
│   └── webhook-events.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/apps.go                 # [apps] section, defaults and clamps
modules/structs/app.go                  # API option and response structs
modules/structs/hook.go                 # InstallationPayload and installation object on payloads
modules/webhook/type.go                 # app event types (installation, installation_repositories)

models/apps/                            # App, AppKey, Installation, InstallationRepository,
│                                       #   InstallationToken, UserAuthorization (uses OAuth2 grant),
│                                       #   ManifestCode, InstallationRequest, AppDelivery link
models/user/user.go                     # bot user creation helper, NewAppTokenUser in user_system.go
models/perm/access/repo_permission.go   # app installation / user-to-server permission branch
models/audit/action.go                  # app:*, app:key:*, app:installation:* actions
modelmigration/v29/v370.go (+ test)     # creates the app tables

services/apps/                          # create/update/delete app, keys, JWT verify, token issue,
│                                       #   install/suspend/uninstall, selection, approval of increases,
│                                       #   manifest conversion, logo fetch
services/auth/app_jwt.go                # Method for the app API group (JWT only)
services/auth/app_token.go              # Method for installation tokens (like deploy_token.go)
services/auth/oauth2.go                 # user-to-server token handling
services/webhook/app.go                 # fan-out of one event to app installations, signing, lifecycle events
services/audit/                         # app audit helpers
services/notify/                        # owner notifications and mail for app changes

routers/api/v1/app/                     # JWT endpoints: /app, /app/installations, token create
routers/api/v1/user/app.go, org/app.go  # management of own and organization apps
routers/api/v1/admin/app.go             # instance-wide suspend
routers/api/v1/repo/app.go              # installations covering a repository
routers/web/user/setting/apps.go        # user app settings (register, keys, deliveries)
routers/web/org/setting/apps.go         # organization apps and installations
routers/web/repo/setting/apps.go        # repo "Apps" tab and requests
routers/web/apps/                       # directory, install screen, manifest confirmation
routers/web/admin/apps.go               # Site administration → Apps

templates/user/settings/apps*.tmpl, templates/org/settings/apps*.tmpl,
templates/repo/settings/apps.tmpl, templates/apps/*.tmpl, templates/admin/apps.tmpl
options/locale/locale_en-US.json        # all UI strings (only this locale)
web_src/js/features/apps/               # small Vue pieces only where needed (repo selector)
custom/conf/app.example.ini             # [apps] options

tests/integration/apps_*_test.go        # token, installation, suspension, webhook, manifest, user token
tests/e2e/apps.test.ts                  # install flow
models/fixtures/                        # app fixtures
```

**Structure Decision**: Single Gitea monolith. New domain model in `models/apps`, business logic in `services/apps`, new web and API routers beside their neighbours, and no new top-level packages.

## Complexity Tracking

No constitution violations to justify.
