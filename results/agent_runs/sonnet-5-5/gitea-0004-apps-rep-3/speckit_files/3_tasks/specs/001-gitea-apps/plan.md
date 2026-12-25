# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Add registered, installable Apps with their own bot identity to Gitea. Apps authenticate with RS256 signed assertions (public keys stored), obtain one-hour installation tokens, or 8-hour user tokens through the existing OAuth2 sign-in flow. Tokens are stored hashed server-side so they can be revoked instantly. Repository access for an app token is computed per request from the installation (selection, approved permissions, suspension), modelled on the existing Actions-task permission path (`GetActionsUserRepoPermission`). Events reuse the repository webhook payloads and delivery queue, fanned out per installation. A manifest flow, admin controls, audit events and metrics complete the feature. Existing OAuth2 applications and PATs are untouched (FR-034).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), TypeScript/Vue 3 + Tailwind (`web_src`), Go HTML templates (`templates`)

**Primary Dependencies**: existing xorm, chi router, `github.com/golang-jwt/jwt/v5` (already in `go.mod`, used for OAuth2/JWT), `modules/egress` for outbound policy, image handling in `modules/avatar`/`modules/images`. No new third-party dependency planned.

**Storage**: Gitea database via xorm, new tables created by a new `modelmigration/v29` migration (next number 370). Logo files via `modules/storage` (same as avatars). Manifest code and held private key stored in a DB row with 10-minute expiry, purged by a cron task.

**Testing**: `go test` unit tests next to models and services, `tests/integration` for API, Git-over-HTTP, webhook and web flows, a migration test under `modelmigration/v29`, `vitest` for TS helpers, and one Playwright e2e for the install flow (`make test-e2e`).

**Target Platform**: Gitea server on Linux, macOS, Windows with SQLite, MySQL, PostgreSQL and MSSQL.

**Project Type**: Web service (Go backend, server-rendered templates with Vue islands).

**Performance Goals**: token issuance p95 < 1 s; event delivery to apps within 10 s for 95% (SC-007); suspension takes effect within 5 s (SC-003).

**Constraints**: Tokens are looked up in the database on every request, so there is no cache that could outlive a suspension. Private keys are never persisted after display. Outbound logo and webhook requests go through the existing egress/host policy on every redirect hop.

**Scale/Scope**: Organizations with thousands of repositories. "All repositories" installations store no per-repository rows; "selected" installations store one row per repository, queried with indexes and pagination.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The binding rules are those in `AGENTS.md` and the `docs` guides, used here as the gates:

| Gate | Status |
|---|---|
| Read `guidelines-backend.md`, `guidelines-frontend.md`, `testing.md`, `development.md` before coding | Required at implement time; noted in tasks |
| Check prior art (GitHub Apps, GitLab) | Done, see research.md R1 |
| No code for theoretical edge cases | Edge cases kept are the ones in the spec |
| Only edit `locale_en-US.json` | Planned |
| Migrations per `development.md` | New `v29` migration plus test |
| Run `make fmt`, `make generate-swagger`, `make lint-*` | Listed in quickstart.md |
| Fewest, fast tests; no sleeps | Planned in research.md R12 |
| Audit log coverage for security events | Uses the existing `services/audit` and `models/audit` |

Result: pass, no violations. Re-checked after Phase 1 design: still pass; no complexity justification needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── web-and-manifest.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/
├── v370.go                      # new app tables
└── v370_test.go
models/app/                      # App, AppKey, Installation, InstallationRepo, AppToken, UserAuthorization, ManifestCode
├── app.go  key.go  installation.go  token.go  manifest.go  permission.go
└── *_test.go
models/user/user.go              # UserTypeBot, bot-user helpers (+ user_system.go style)
models/perm/access/
└── repo_permission.go           # GetAppTokenRepoPermission (installation/user tokens)
models/git/protected_branch*.go  # allowlist entries accept bot users
models/audit/action.go           # app.*, installation.* actions
modules/setting/app.go           # [app] settings
modules/structs/app.go           # API structs
modules/metrics/collector.go     # app gauges/counters
services/app/                    # register, keys, assertion verify, token issue/revoke, install, approvals, manifest, logo fetch
services/auth/app.go             # auth Method: installation + user tokens (REST, Git, LFS, packages)
services/webhook/app.go          # per-installation fan-out, signing, lifecycle events
services/cron/                   # purge expired tokens and manifest codes
routers/api/v1/app/              # JWT-authenticated /app endpoints, installation token endpoints
routers/api/v1/user/app.go  org/app.go  admin/app.go
routers/web/app/                 # settings, install, directory, manifest, repo Apps tab
routers/web/admin/apps.go
routers/web/user/setting/apps.go
templates/app/  templates/user/settings/apps*.tmpl  templates/admin/apps*.tmpl  templates/repo/settings/apps.tmpl
web_src/js/features/app-*.ts     # permission picker, install selection, manifest page
options/locale/locale_en-US.json
docs/                            # none; user docs live in the separate docs repo
tests/integration/app_*_test.go
tests/e2e/app-install.test.ts
```

**Structure Decision**: Follow Gitea's existing layered layout (models → services → routers → templates), with a new `models/app` and `services/app` package pair and a new auth `Method` registered beside OAuth2 and Basic. Bot accounts reuse `user_model.User` with a new bot user type, so authorship, mentions, avatars and protected-branch allowlists work without parallel code paths.

## Complexity Tracking

No constitution violations to justify. One deliberate departure from a simpler design is recorded in research.md R4 (database-backed token lookup instead of stateless signed tokens), made because FR-010 requires instant revocation.
