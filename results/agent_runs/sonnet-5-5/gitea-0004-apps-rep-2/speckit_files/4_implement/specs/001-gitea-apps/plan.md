# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Add first-class installable integrations ("Apps") to Gitea: an app registry with a `<slug>[bot]` identity, owner-reviewed installations with a repository selection, RS256 app JWTs exchanged for one-hour installation tokens (API, Git over HTTP, LFS, packages), user-to-server tokens through the existing OAuth2 authorization-code flow capped by the user's own rights, a single signed event stream, owner-approved permission widening, manifest-based creation, branch-protection allowlisting for bots, site administration, and audit.

Technical approach (details in [research.md](research.md)):

- A new `models/app` package holds the tables ([data-model.md](data-model.md)). The bot is a regular `user` row of the existing `UserTypeBot` with `ProhibitLogin`, no password and no regular-user counting.
- Installation tokens are opaque, prefixed, stored hashed like access tokens, and authenticated by a new `auth.Method` placed first in the API/Git/LFS/package auth groups. Every use re-reads installation, app and token state, which gives instant suspension (FR-018) without a revocation list.
- The authenticated bot carries a new `ExtDoerData` kind. `GetDoerRepoPermission` dispatches on it (like Actions tasks and deploy keys) and returns the permission capped by the token's repositories and the app permission categories. The same categories also map to a deny-by-default set of token scopes so the existing route-level scope checks block everything outside them.
- User-to-server reuses `OAuth2Application`/`OAuth2Grant` (an app owns one linked `OAuth2Application`), so authorization, refresh and revocation are unchanged. Tokens of such applications resolve to the user plus an app-user `ExtDoerData`, and permission is the minimum of the user's permission and the installation's, evaluated per request.
- Events fan out from `services/webhook.PrepareWebhooks`, the single choke point for repository events, into a new `app_delivery` table delivered through the existing webhook HTTP/egress code.
- Manifest logo fetches use `egress.NewWebhookPolicy`, the policy the spec names as the outbound host restriction, on every redirect hop.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, module `gitea.dev`); TypeScript, Vue and Tailwind for the web UI; Go HTML templates

**Primary Dependencies**: chi router, XORM, `github.com/golang-jwt/jwt/v5` (already a dependency, used for RS256 verification), existing `modules/egress`, `modules/secret`, `services/webhook`, `services/oauth2_provider`, `services/audit`, `services/mailer`, `services/notify`. No new Go modules.

**Storage**: Gitea's SQL database (SQLite, MySQL, PostgreSQL, MSSQL) via XORM; new tables plus a few added columns, migration in `modelmigration/v1_27`. App logos use the existing avatar storage.

**Testing**: `go test` unit tests next to code; integration tests in `tests/integration/` (SQLite by default); migration test in `modelmigration/v1_27`; Vitest for any new TS; one e2e Playwright test for the install screen.

**Target Platform**: Linux/macOS/Windows server binary and containers (as for Gitea).

**Project Type**: Web service (Go backend with server-rendered templates and a small TS/Vue frontend).

**Performance Goals**: Token validity re-checked on every request within SC-002's 5 s cut-off, so no cache longer than 1 s. App auth adds at most two indexed lookups per request. Event fan-out adds one indexed query per event, skipped when no installation exists.

**Constraints**: Instant cut-off on suspend, uninstall or key deletion; no secret is stored recoverably; private keys are never stored; installation token lifetime capped at 1 hour; existing OAuth2 apps, access tokens and webhooks must behave unchanged (SC-009); all new outbound requests obey the egress policy.

**Scale/Scope**: Up to 100 apps per owner, 2 keys per app, installations per account unbounded (paginated). About 9 new tables, 40 functional requirements, REST endpoints for app-level, installation-level and management operations.

No NEEDS CLARIFICATION remain; the choices that the spec leaves open are recorded in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unmodified template with no ratified principles, so it imposes no gates. The repository's `AGENTS.md` and `docs/guidelines-*.md` are used as the effective gates:

| Gate | Status |
|------|--------|
| Dependency direction `cmd → routers → services → models → modules` | Pass: models in `models/app`, logic in `services/app`, handlers in `routers/`. |
| Avoid migrations unless needed | Pass with justification: new tables and columns are unavoidable; one migration (see Complexity Tracking). |
| API routes: swagger comments, structs in `modules/structs`, pagination, `X-Total-Count`, GitHub-compatible naming | Pass: contracts in [contracts/](contracts/) follow GitHub's `/app`, `/app/installations`, `/app-manifests` shapes. |
| New config documented in `custom/conf/app.example.ini` | Planned (`[apps]` section). |
| Audit: events via `services/audit` without secrets | Planned (FR-039). |
| Tests: fewest/fastest, extend existing | Planned: unit tests for pure logic, few integration tests across stories. |
| Locale: only `locale_en-US.json` | Planned. |
| No new dependency | Pass. |

Post-design re-check: still passes. No gate was violated by the Phase 1 design.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md           # app-JWT and installation-token endpoints
│   ├── management-api.md    # owner/admin management endpoints
│   ├── manifest.md          # manifest flow and conversion endpoint
│   ├── events.md            # delivery format and lifecycle events
│   └── web-routes.md        # web UI routes
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
models/app/                       # App, AppKey, Installation, InstallationRepo, InstallationToken,
                                  # ManifestCode, Delivery, permission/event catalog and diff logic
models/user/user_extdata.go       # + app-installation and app-user doer kinds
models/perm/access/repo_permission.go   # + dispatch for app doers
models/auth/oauth2.go             # + app_id on OAuth2Application
models/git/protected_branch.go    # allowlist checks unchanged; bots are plain user IDs
models/issues, models/repo        # + via_app_id on issue, comment, review, release
modelmigration/v1_27/             # new migration + test
modules/setting/apps.go           # [apps] settings
modules/structs/app.go            # API request/response structs
modules/webhook/                  # installation event types
services/app/                     # registration, keys, JWT verify, install, tokens, suspend,
                                  # approval, manifest, logo fetch, delivery, notifications
services/auth/app.go              # AppJWT and AppInstallationToken auth methods
services/webhook/webhook.go       # fan-out hook into app deliveries
services/audit + models/audit     # new actions
routers/api/v1/app/               # /app, /app/installations, token endpoints
routers/api/v1/{user,org,admin}/  # management endpoints
routers/api/v1/swagger/           # registered structs
routers/web/app/                  # app settings, install screen, manifest, directory
routers/web/admin/apps.go         # Site administration → Apps
routers/web/repo/setting/         # repo Apps settings, protected branch user search
templates/app/, templates/user/settings/, templates/org/settings/, templates/admin/, templates/repo/settings/
web_src/js/features/              # install screen and logo error rendering, if JS is needed
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/                # app_*_test.go
```

**Structure Decision**: Extend the existing single Go backend following Gitea's layered layout. Subpackages are singular (`models/app`, `services/app`) with snake_case import aliases (`app_model`, `app_service`) per the backend guidelines.

## Complexity Tracking

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| One schema migration with ~9 tables and 5 added columns | The feature stores new entities and the "via app" attribution on existing records | Overloading access tokens or webhooks cannot express installations, selection, approval state or per-installation token reach. |
| Separate `app_delivery` table instead of reusing `hook_task` | `hook_task.hook_id` points at a `webhook`; one app event stream spans many installations and the app is not a webhook | Creating a webhook row per installation would put app-owned hooks in repository/owner webhook UIs and API, which spec forbids implicitly (one event stream, owner-managed only by the app owner). |
| Per-request installation state lookups | Required by FR-018 and SC-002 | A revocation list or cache above a few seconds breaks the 5-second cut-off. |
