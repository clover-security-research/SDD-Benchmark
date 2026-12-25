# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Its design artifacts are [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Gitea Apps lets an organization or user install an integration that acts as its own bot
account (`<slug>[bot]`), with credentials limited to the repositories and permissions chosen
at install time, and short-lived (one hour) installation tokens. Apps authenticate with a
private key they hold, receive one signed event stream for all their installations, can be
created from a manifest, and can act for a user through OAuth2 with an "acting as" badge.

Technical approach (details in [research.md](research.md)):

- Identity: one `UserTypeBot` user per app, which already cannot sign in and uses no seat.
- Credentials: opaque installation tokens stored hashed, checked against installation state on
  every request so suspension is immediate. Apps prove identity with an RS256 JWT signed by one
  of their two active keys (`golang-jwt/jwt/v5`, already a dependency).
- Permissions: an installation branch in `models/perm/access`, the same extension point deploy
  keys and Actions job tokens use, carried in the doer's `ExtDoerData`.
- Events: the existing webhook queue and redelivery, with app webhooks marked by `webhook.app_id`.
- User authorization: the existing OAuth2 provider with app-specific lifetimes (8 hours, 30 days).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain `go1.27.4`); TypeScript with Vue 3 for interactive pages

**Primary Dependencies**: chi (routing), XORM (ORM), `github.com/golang-jwt/jwt/v5` (already in `go.mod`), Go HTML templates, Vue 3, Fomantic-UI, Tailwind CSS. No new dependencies are expected; any `go.mod` change must be justified in the PR (`docs/guidelines-backend.md`).

**Storage**: Relational database through XORM (SQLite by default, MySQL, PostgreSQL and MSSQL supported). One new migration (`modelmigration/v370.go`) adds the tables in [data-model.md](data-model.md) and the `webhook.app_id` column. Logos go to a new `AppLogos` object storage, wired like `RepoAvatars`.

**Testing**: `go test` unit tests next to the code (`make test-backend`); integration tests in `tests/integration` (`make test-integration`); Vitest for TypeScript (`make test-frontend`); Playwright e2e (`make test-e2e`); migration tests (`make test-migration`). Single-test commands are listed in [quickstart.md](quickstart.md).

**Target Platform**: Linux server running the Gitea web and Git service; the feature must work with the same deployment as today.

**Project Type**: web-service (Gitea is a single Go binary with a web UI and an API).

**Performance Goals**: Each installation-credential request adds one indexed token lookup that also reads the installation's suspension state. Git push and clone add that same lookup. Event fan-out adds one query per event for the apps covering the repository. Spec targets: install in under 3 minutes (SC-001), manifest to running app in under 2 minutes (SC-004), owner-visible permission change within 1 minute (SC-006), suspension effective with no delay (SC-003).

**Constraints**:
- Installation credentials expire at most one hour after issue (FR-007); the setting cannot exceed one hour.
- Suspension and uninstall stop credentials at once, so no cache may hold installation state across requests (FR-009, SC-003).
- Private keys are shown once and never stored (FR-002).
- Logo and any other server-side fetch of a user-supplied URL uses the webhook host allowlist and size, redirect and time limits (FR-025).
- Feature off by default and switchable per instance (FR-032).
- Queries must work on MySQL, PostgreSQL and MSSQL as well as SQLite (`docs/guidelines-backend.md`, XORM gotchas).
- Each integration test must finish in under 2 seconds and each e2e test in under 4 seconds (`AGENTS.md`).

**Scale/Scope**: Up to 100 apps per owner (FR-001). Installations per app and repository selections are not capped by the spec and are indexed for lookup. The beta covers four design partners behind the feature switch (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified version. There are no constitutional principles to gate against, so none can fail. The binding rules are the repository's own, in `AGENTS.md` and `docs/`. They are applied as gates below.

| Rule (source) | How this plan meets it | Status |
| :--- | :--- | :--- |
| Read the area guides before coding (`AGENTS.md`) | Backend, frontend, testing and development guides were read for this plan. | PASS |
| Check prior art before designing (`AGENTS.md`) | Done for this plan: in-repo precedents and GitHub docs (research.md). Upstream Gitea issues and PRs were not searched (no `gh` CLI). | PASS with open gap |
| Migrations for changed database structs (`docs/development.md`) | One migration, `v370`, plus migration tests. | PASS |
| New config options update `app.example.ini` and docs (`docs/development.md`) | `[app]` section in `custom/conf/app.example.ini`; the cheat-sheet change is a companion PR in the docs repository. | PASS |
| Swagger for API changes (`AGENTS.md`) | `make generate-swagger` after route changes; request and response structs in `modules/structs`. | PASS |
| API follows GitHub naming (`docs/guidelines-backend.md`) | Routes in [contracts/rest-api.md](contracts/rest-api.md) match the GitHub Apps paths. | PASS |
| Lists paginated with `X-Total-Count` (`docs/guidelines-backend.md`) | Installation lists in the contract. | PASS |
| Transactions for multi-row changes (`docs/guidelines-backend.md`) | Install, manifest confirm and uninstall run in `db.WithTx`. | PASS |
| Templates use explicit struct data (`docs/guidelines-backend.md`) | Pages get typed structs from the handler. | PASS |
| Frontend: Vue for complex pages, Go templates for simple ones (`docs/guidelines-frontend.md`) | Forms and lists are Go templates; the key and install forms use fetch-action helpers. | PASS |
| Tests: prefer unit tests, fastest integration coverage (`docs/testing.md`) | Logic in `models/app` and `services/app` gets unit tests; integration tests cover the HTTP and auth paths only. | PASS |

**Post-design re-check**: No new violation came from the design. The one exception to a repository default is the separate OAuth2 lifetimes for apps (research D6). It is needed by the spec and does not change existing OAuth2 settings.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions D1–D15
├── data-model.md            # Phase 1 output: entities and rules
├── quickstart.md            # Phase 1 output: validation scenarios
├── contracts/               # Phase 1 output
│   ├── rest-api.md
│   ├── webhook-deliveries.md
│   ├── manifest.md
│   ├── credential-surfaces.md
│   └── web-ui.md
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

The layout follows the layers in `docs/guidelines-backend.md`: `cmd → routers → services → models → modules`.

```text
models/app/                          # NEW: app, key, installation, credential, manifest code, permission vocabulary
├── app.go, app_key.go, installation.go, installation_repo.go
├── credential.go, manifest_code.go, permission.go, attribution.go
└── *_test.go                        # unit tests for slug, key limit, permission narrowing, expiry

models/git/check_run.go              # NEW: check runs (research D9)
models/git/commit_status_summary.go  # MODIFIED: required checks read check runs
models/perm/access/repo_permission.go# MODIFIED: installation branch in GetDoerRepoPermission
models/user/user_extdata.go          # MODIFIED: installation doer data (encode/decode)
models/user/user_system.go           # MODIFIED: bot user creation path that bypasses username validation
models/webhook/webhook.go            # MODIFIED: app_id column
models/audit/                        # MODIFIED: app.* action names (research D14)

modelmigration/v370.go               # NEW: tables from data-model.md and webhook.app_id
modelmigration/migrations.go         # MODIFIED: register migration 370

modules/setting/app.go               # NEW: [app] section
modules/setting/storage.go           # MODIFIED: AppLogos storage
modules/storage/storage.go           # MODIFIED: AppLogos bucket
modules/structs/app.go               # NEW: request and response types
routers/api/v1/swagger/              # MODIFIED: register new structs and options
custom/conf/app.example.ini          # MODIFIED: [app] section

services/auth/app_installation.go    # NEW: installation-credential auth method (research D5)
services/auth/app_jwt.go             # NEW: app JWT auth method for /app routes
services/app/                        # NEW: register, keys, install, suspend, credentials, manifest, logo, notify
services/oauth2_provider/            # MODIFIED: accept per-app lifetimes (research D6)
services/webhook/notifier.go         # MODIFIED: app fan-out and installation lifecycle events
services/webhook/app.go              # NEW: which apps receive an event for a repository
services/audit/                      # MODIFIED: record app events with changed fields
cmd/hook.go                          # VERIFY: installation doer data reaches hooks for HTTP pushes (research D4)

routers/api/v1/app/                  # NEW: /app, /app/installations, /installation/token routes
routers/api/v1/api.go                # MODIFIED: register routes and auth group
routers/api/packages/api.go          # MODIFIED: installation credential in package auth group
routers/web/web.go                   # MODIFIED: installation credential in Git HTTP and LFS groups; page routes
routers/web/user/setting/apps.go     # NEW: user apps, keys, deliveries
routers/web/org/setting/apps.go      # NEW: organization apps and installations
routers/web/repo/setting/apps.go     # NEW: repository Apps tab and requests
routers/web/admin/apps.go            # NEW: site administration
routers/web/app/manifest.go          # NEW: manifest submit, confirm, exchange

templates/user/settings/apps/        # NEW: list, edit, keys, deliveries
templates/org/settings/apps/         # NEW
templates/repo/settings/apps.tmpl    # NEW: Apps tab
templates/admin/apps/                # NEW
templates/apps/                      # NEW: install page, manifest confirm page

web_src/js/features/app-*.ts         # NEW only where Go templates are not enough (key generation, delivery redelivery)

tests/integration/app_*_test.go      # NEW: install, credential, suspension, manifest, events, Git and API paths
tests/e2e/app-*.test.ts          # NEW: install flow and manifest confirmation (Playwright)
```

**Structure Decision**: Extend the existing Gitea monolith. New code goes into one new model
package (`models/app`) and one new service package (`services/app`), following the singular
subpackage convention (`models/auth`, `models/webhook`). Credential checks extend existing
extension points (`GetDoerRepoPermission`, `auth.Method` groups, the webhook notifier) instead
of adding a second access path. No separate service or binary is introduced.

**Delivery sequence** (from the PRD's milestone plan, which the spec keeps for sequencing only):

1. Registration, keys and bot account (US3) with the migration and feature switch.
2. Installations, installation credentials and repository permissions (US1, US2, US4, US10).
3. Event fan-out, delivery history and manifests (US5, US6).
4. User authorization, check runs, branch-protection use, notifications and admin pages (US7, US8, US9).

Each step is independently testable, as the spec requires.

## Complexity Tracking

> Constitution has no ratified principles, so no constitutional violation needs justifying. The
> table lists the choices that add structure beyond the simplest option.

| Violation | Why Needed | Simpler Alternative Rejected Because |
| :--- | :--- | :--- |
| New `services/auth` methods (installation credential and app JWT) | Four surfaces (REST, Git, LFS, packages) must accept the same credential and enforce the same limits (FR-008). | Per-surface middleware duplicates the state checks and risks a path that skips them. |
| New `check_run` model | The repository has no check-run model, and the spec requires check runs as required checks (FR-021). | Storing check runs as commit statuses loses conclusions, names and details. |
| Separate `AppLogos` object storage | Logos must survive independently of avatars and be cleaned up with the app (FR-025). | Reusing `Avatars` mixes lifecycles and cleanup rules. |
| Generic `app_content_attribution` table | Four content types need the same "via app" badge (FR-014) without changing four models. | An `app_id` column on each content table needs four migrations and four joins. |
| App-specific OAuth2 lifetimes | The spec's 8 hours and 30 days differ from the global OAuth2 defaults, and existing OAuth2 apps must not change. | Changing the global defaults would silently alter every existing OAuth2 application. |
