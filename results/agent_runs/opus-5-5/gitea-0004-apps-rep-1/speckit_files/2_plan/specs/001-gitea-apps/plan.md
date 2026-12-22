# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add GitHub-App-style integrations to Gitea: users and organization owners register apps, each with a non-interactive bot account `<slug>[bot]`, RS256 keys and a hidden delivery webhook. Account owners install an app on all or selected repositories. Apps authenticate with a short JWT assertion and exchange it for one-hour `gta_` installation tokens that act as the bot on REST, Git over HTTP, LFS and packages, or act for a user through the existing OAuth2 provider with permissions capped by both the user and the installation.

The technical approach reuses the existing credential-to-doer pattern. Deploy-key and Actions tokens already set `ExtDoerData` on the doer, and `access_model.GetDoerRepoPermission` dispatches on it to compute a dedicated repository permission. Apps add two ExtDoerData kinds that are re-evaluated against live installation state on every request. Suspension, selection changes and permission reductions therefore take effect at once. Events, signing, retries and redelivery reuse the webhook sender; logo downloads reuse the egress policy; user authorization reuses OAuth2 grants; audit uses the existing `models/audit` catalog.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`), TypeScript, Go HTML templates

**Primary Dependencies**: chi router, XORM, `github.com/golang-jwt/jwt/v5` (already present), Fomantic-UI/Tailwind; no new dependencies

**Storage**: SQLite/MySQL/PostgreSQL/MSSQL through XORM; logos in `storage.Avatars`

**Testing**: Go unit tests next to code, integration tests in `tests/integration/`, one Playwright e2e in `tests/e2e/`, `make test-migration`

**Target Platform**: Linux/macOS/Windows server (single binary)

**Project Type**: Web service with server-rendered UI and REST API (existing monolith)

**Performance Goals**: Token verification is one indexed lookup (token hash) plus installation/app rows per request, cached per request through the existing repo-permission cache key. Event fan-out adds one indexed query per event (installations on the repository owner).

**Constraints**: Revocation is immediate (no long-lived permission caches across requests). Tokens and keys are stored irreversibly, except manifest-code secrets, which are encrypted for at most 10 minutes. Every new outbound request obeys the egress host policies. All migrations are cross-database (MSSQL TEXT and identity rules).

**Scale/Scope**: ≤100 apps per owner, ≤2 keys per app, 1 installation per app per account; 9 user stories, 46 FRs, about 10 new tables/columns, about 25 API routes, about 15 pages

No NEEDS CLARIFICATION remain. All unknowns are resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates are therefore taken from the repository's binding rules, `AGENTS.md` and `docs/guidelines-*.md`:

| Gate | Pre-design | Post-design |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` | Planned | ✅ models in `models/app`, logic in `services/app`, HTTP in `routers/*`; `models/perm/access` imports `models/app` (models→models allowed, no cycle: `models/app` imports only `models/user`, `models/repo`, `models/auth`, `models/db`) |
| Prior art checked (GitHub, GitLab) | ✅ | ✅ research.md "Prior art"; API paths follow GitHub |
| API rules: structs in `modules/structs`, swagger, pagination, status codes, `make generate-swagger` | Planned | ✅ contracts/rest-api.md |
| New config: `app.example.ini` + cheat-sheet companion PR | Planned | ✅ contracts/configuration.md |
| Migrations only when necessary, `SyncAllTables`-safe indexes, cross-DB | Justified: new feature tables and columns are unavoidable | ✅ data-model.md lists all changes |
| No theoretical edge cases | ✅ every edge case comes from the spec | ✅ |
| Locale only in `locale_en-US.json` | Planned | ✅ |
| Tests: fewest/fastest, unit where isolated, integration < 2 s, e2e < 4 s | Planned | ✅ quickstart.md |
| Security: no secret logged/audited, irreversible token storage, egress policy | ✅ | ✅ research R5, R11, R12, R15 |
| Copyright year 2026 on new Go files; sizes as multiplications | Planned | ✅ |

Result: **PASS** (no violations, Complexity Tracking empty).

## Decisions taken without clarification

Nobody was available to answer questions. These choices were made and recorded in research.md:

1. RS256 with 3072-bit RSA keys; assertion `iss` = App ID; keys searched only within that app (R4).
2. Packages: owner-wide only for *all repositories* installations; *selected* installations reach only packages linked to covered repositories (R3).
3. `member` event = collaborator changes (repository) and team-membership changes (organization), the latter gated by `organization_members: read` (R10).
4. Manifest POST is session-less and stored as a 1-hour draft because session cookies are `SameSite=Lax` (R11).
5. Commits made through the API with user-to-server tokens: the user is the author and the bot is the committer. Other content gets a `via_app_id` column (R8).
6. In-app notifications use a new notification source with an `app_id` column (R13).
7. Installation management is exposed in the API (Gitea-only endpoints), app registration and keys in the UI only (contracts/rest-api.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-authentication.md
│   ├── rest-api.md
│   ├── webhook-events.md
│   ├── manifest.md
│   ├── web-ui.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/apps.go                     # [apps] section (new)
├── structs/app.go                      # API structs (new)
├── webhook/type.go                     # + installation, installation_repositories, member events
└── metrics/collector.go                # + app gauges

models/
├── app/                                # new package
│   ├── app.go  key.go  installation.go  installation_repo.go
│   ├── token.go  manifest.go  request.go  permission.go  error.go
│   └── *_test.go, main_test.go
├── fixtures/app*.yml                   # test fixtures
├── user/user_extdata.go                # + extDoerAppInstallation, extDoerAppUser
├── user/user_system.go                 # GetDoerPermissionUser decodes new kinds
├── perm/access/repo_permission.go      # dispatch + getAppInstallationTokenRepoPermission, app-user intersection
├── webhook/webhook.go, webhook_system.go  # AppID column, app_id = 0 filters
├── activities/notification.go          # NotificationSourceApp, AppID
├── issues/{issue,comment,review}.go, repo/release.go  # ViaAppID
├── audit/action.go                     # app:* actions
└── git/protected_branch.go             # allowlist accepts covered app bots

modelmigration/v29/v370.go …            # create app tables; add columns

services/
├── app/                                # new: create/update/delete, keys, install, selection,
│   │                                   # suspend, accept, tokens, manifest, logo, events, notify
├── auth/app_assertion.go               # AppAssertion method (JWT)
├── auth/app_token.go                   # gta_ verification for Basic/OAuth2/Git/LFS/packages
├── auth/oauth2.go, basic.go            # app user-to-server doer data
├── oauth2_provider/access_token.go     # per-app token lifetimes
├── webhook/webhook.go, notifier.go     # app fan-out, lifecycle + member events
├── notify/notifier.go                  # + collaborator/team membership methods
├── context/package.go                  # app bot package access
├── repository/transfer.go, delete.go   # selection cleanup
├── user/, org/                         # bot account guards
├── mailer/mail_app.go                  # permission-change & request mails
├── audit/                              # record app events
└── cron/tasks_basic.go                 # cleanup_apps

routers/
├── api/v1/api.go                       # /app, /installation, /apps, /user|orgs/installations, /admin/apps, /app-manifests
├── api/v1/app/                         # new handlers
├── api/v1/swagger/app.go, options.go
├── web/web.go                          # routes from contracts/web-ui.md
├── web/app/                            # new: directory page, install flow, manifest
├── web/user/setting/apps.go, installations.go
├── web/org/setting_apps.go, setting_installations.go
├── web/repo/setting/apps.go
├── web/admin/apps.go
└── web/auth/oauth2_provider.go         # app consent variant

templates/
├── user/settings/apps*.tmpl, installations*.tmpl
├── org/settings/apps*.tmpl, installations*.tmpl
├── shared/app/*.tmpl                   # forms, permission matrix, install page, badges
├── explore/apps.tmpl, app/view.tmpl, app/install.tmpl, app/manifest_confirm.tmpl
├── repo/settings/apps.tmpl, admin/app/list.tmpl
└── mail/user/app_*.tmpl

web_src/js/features/app-permissions.ts  # small: event checkboxes follow permission levels
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/app_*_test.go           # registration, token, suspend, events, user-to-server, manifest, permission change, branch protection
└── e2e/apps.test.ts                    # register → install → suspend UI flow
```

**Structure Decision**: The feature lives inside the existing Gitea monolith with its standard layering. One new model package `models/app`, one new service package `services/app`, new router sub-packages `routers/api/v1/app` and `routers/web/app`, and targeted changes to auth, permission, webhook, notification and audit code. No new top-level directories.

## Implementation phases (for /speckit-tasks)

1. **Foundation**: settings, models and migrations, permission types, bot account creation and guards, audit actions.
2. **US1**: registration UI, keys, logo upload.
3. **US2 + US4**: install service (single entry for UI, API and links), selection, suspend/uninstall, repo settings page, admin suspension.
4. **US3**: assertion auth method, token issue and verification, permission dispatch, Git/LFS/packages, `/installation/*`.
5. **US5**: webhook `app_id`, fan-out, lifecycle events, deliveries UI.
6. **US6**: OAuth2 reuse, app-user permission intersection, `via_app` attribution.
7. **US7**: manifest draft, confirmation, logo fetcher, conversion.
8. **US8**: change diff, acceptance, notifications and mail, immediate reductions.
9. **US9**: branch protection pickers and validation, required statuses.
10. **Cross-cutting**: metrics, cron cleanup, swagger, docs PR, e2e.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
