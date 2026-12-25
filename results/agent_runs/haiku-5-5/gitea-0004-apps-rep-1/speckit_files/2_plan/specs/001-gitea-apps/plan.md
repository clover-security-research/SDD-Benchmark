# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` (spec directory name; no git branch exists for it) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: Decisions taken without a human to answer are recorded in [research.md](research.md) (entries R-01 to R-16).

## Summary

Gitea Apps lets an integration register under a user or organization, get its own bot account, be installed on selected repositories of an account, and act through short-lived installation tokens. Apps authenticate to Gitea with RS256 JWTs signed by one of their keys. Events go to one webhook per app with an `installation` object. The design reuses what Gitea already has: `UserTypeBot` accounts, `AccessTokenScope` categories, the OAuth2 provider for user-to-server tokens, the webhook queue and retry policy, the audit log, and `golang-jwt/v5`. New code lives in new `models/app`, `services/app`, `routers/api/v1/app` and `routers/web/app` packages. The API follows the GitHub Apps shape because the backend guidelines require GitHub API compatibility.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4); TypeScript only where a page needs it

**Primary Dependencies**: chi (routing), XORM (ORM), `github.com/golang-jwt/jwt/v5` (already in `go.mod`, used by `services/oauth2_provider`), `golang.org/x/image` (already used by `modules/avatar`), Go templates with Fomantic-UI and Tailwind for pages

**Storage**: Relational database through XORM (SQLite, MySQL, PostgreSQL, MSSQL), new tables registered with `db.RegisterModel`; logo files in object storage through `modules/storage` (new `AppLogos` bucket, mirroring `RepoAvatars`)

**Testing**: `go test` unit tests next to the code; integration tests in `tests/integration/` (`make test-integration#TestName`); migration tests in `modelmigration/` for the one changed existing table; Playwright e2e (`GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`); `pnpm exec vitest` only if a Vue component is added

**Target Platform**: Gitea server (Linux, Windows, macOS builds as today); app developers call it over HTTPS

**Project Type**: Web service with REST API, Git/LFS/package HTTP surfaces and server-rendered web UI

**Performance Goals**: Installation token issuance and app JWT verification in the same range as an existing PAT check (one DB lookup each, no new network calls on the request path); webhook fan-out queued, not sent inline; logo fetch bounded at 10 s (spec FR-037)

**Constraints**: Installation token lifetime fixed at 1 h or less (FR-011); app JWT `exp` at most 10 min with 60 s clock skew (FR-006); suspension takes effect on the next request, so no suspension cache (SC-003); logo fetch goes through `modules/egress` policy; `[apps]` settings are instance-wide only; no new seat accounting for bot users

**Scale/Scope**: Up to 100 apps per owner (`MAX_APPS_PER_OWNER`), 2 active keys per app, 1 webhook per app; 9 user stories and 43 functional requirements in `spec.md`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`, no version or ratification date). It defines no principles, so there is no gate to evaluate. The repository's own rules in `AGENTS.md` and `docs/` are applied as the working constraints instead, and they are not violated by this plan:

- Backend layering follows `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`).
- Subpackages use singular names (`models/app`, `services/app`, `routers/api/v1/app`).
- New API request and response bodies are defined in `modules/structs/` and registered in `routers/api/v1/swagger/` (`docs/guidelines-backend.md`).
- New `[apps]` options update `custom/conf/app.example.ini` and need the documentation companion PR (`docs/development.md`).
- Database changes use `db.RegisterModel` for new tables, and a `modelmigration` entry only for the changed `webhook` table (`docs/development.md`).
- Pages are server-rendered Go templates; no Vue component is planned for v1 (`docs/guidelines-frontend.md`).

Result after Phase 0: PASS (no principles to violate). Re-check after Phase 1 design: PASS, unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0: decisions R-01 to R-16
├── data-model.md        # Phase 1: entities, tables, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── app-api.md       # REST endpoints for app JWT and installation tokens
│   ├── webhook.md       # Delivery headers, payload and installation object
│   └── manifest.md      # Manifest submission, confirmation and code exchange
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
models/app/                          # New: App, AppKey, Installation, InstallationRepository,
│                                    #      InstallationToken, UserAuthorization, ManifestCode
models/webhook/webhook.go            # Changed: AppID column (see R-05)
models/audit/action.go               # Changed: app:* and installation:* actions
models/user/                         # Changed: bot account creation helper for apps (R-01)
modules/webhook/type.go              # Changed: installation, installation_repositories, check_run, member events
modules/structs/app.go               # New: request and response structs
modules/setting/app.go               # New: [apps] section
modules/storage/storage.go           # Changed: AppLogos bucket
services/app/                        # New: registration, keys, installations, tokens, manifests, logos
services/auth/app.go                 # New: app JWT and installation token auth methods
services/webhook/                    # Changed: per-installation fan-out and installation object
services/audit/                      # Existing audit writer, used as-is
routers/api/v1/app/                  # New: /app, /app/installations, /installation/token
routers/api/v1/swagger/              # Changed: registration of the new structs
routers/web/app/                     # New: register, keys, manifest, install, directory pages
routers/web/admin/                   # Changed: Site administration → Apps page
routers/web/repo/                    # Changed: repository Apps tab
routers/web/user/                    # Changed: authorized apps in user settings
templates/app/                       # New: Go templates for the pages above
templates/repo/apps/                 # New: repository Apps tab
custom/conf/app.example.ini          # Changed: [apps] section
modelmigration/v29/v370.go           # New: webhook.app_id column (next number after v369)
tests/integration/api_app_*_test.go  # New: integration tests for API flows
tests/e2e/app-*.test.ts              # New: install and manifest e2e flows
```

**Structure Decision**: Use the existing layered Gitea backend rather than a separate service. New domain code goes into four new packages (`models/app`, `services/app`, `routers/api/v1/app`, `routers/web/app`) so that the feature is easy to review and to disable with `[apps] ENABLED`. Changes to shared code (`models/webhook`, `services/auth`, `services/webhook`, `models/audit`, `modules/webhook`, `routers/web/admin`, the repository tabs) are kept to the minimum hooks needed. Frontend is Go templates, because the pages are forms and lists, which the frontend guide assigns to templates.

## Complexity Tracking

> Constitution has no ratified principles, so there are no gate violations. The entries below are the deliberate complexity this plan adds beyond the spec, with reasons.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Webhook row with `app_id` plus a migration | Spec FR-032 requires the existing retry policy and FR-030 redelivery, both implemented on `HookTask` | A separate delivery table would duplicate the queue, retries and cleanup (R-05) |
| Login name `<slug>-bot` instead of `<slug>[bot]` | Gitea usernames must match `^[\da-zA-Z][-.\w]*$` (`modules/validation/helpers.go`), so brackets cannot be stored | Relaxing the username rule affects every account, routing and Git URLs (R-01) |
| New auth methods in `services/auth` | App JWT and installation tokens must work on API, Git, LFS and packages (FR-012) | Per-surface checks would drift apart and miss a surface |
| Four new packages | Keeps Gitea Apps reviewable and switchable with one flag | Adding files to existing packages mixes unrelated lifecycles |
