# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class apps to Gitea: an app is registered by a user or organization, gets a `<slug>[bot]` account and signing keys, is installed by an account owner on all or selected repositories, authenticates with a short-lived signed credential, obtains installation tokens (≤ 1 h) and user-to-server tokens (8 h), and receives one signed event stream.

Technical approach, in one paragraph: app-authenticated requests are represented with the codebase's existing credential-on-doer mechanism (`User.ExtDoerData`), carrying only the credential's ID. A single resolver in `models/perm/access` turns that ID into repository permissions from the **current** database state, so the API, Git over HTTP, LFS, the pre-receive hook and packages all get the same answer and suspension, uninstall and reductions apply to tokens already issued. On top of that, app doers pass a **default-deny route allowlist**: a route that is not listed with a permission category is closed to them. User authorization reuses the OAuth2 provider with an app-owned client; event delivery reuses the webhook signing code, HTTP client and outgoing-request policy; logo fetching uses the instance's security egress policy. Details and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (backend), TypeScript + Vue 3 / Go HTML templates (frontend)

**Primary Dependencies**: chi router via `modules/web`, XORM, `github.com/golang-jwt/jwt/v5`, `golang.org/x/crypto` (HKDF), `golang.org/x/image` via `modules/avatar`, `modules/egress` outgoing-request policies, existing OAuth2 provider (`services/oauth2_provider`), webhook delivery (`services/webhook`), audit log (`services/audit`). **No new Go or npm dependency.**

**Storage**: the instance database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM, eight new tables and two small column additions ([data-model.md](data-model.md)); avatar object storage for logos

**Testing**: Go unit tests next to the code (`models/unittest` fixtures), integration tests in `tests/integration`, migration test via `make test-migration`, one Playwright e2e test in `tests/e2e`

**Target Platform**: Gitea server on Linux, macOS, Windows; all four supported databases

**Project Type**: web service with server-rendered UI and REST API (existing monolith)

**Performance Goals**: an app-token request adds at most three indexed lookups (token, installation, app) plus one coverage lookup per repository; no measurable change for requests without app credentials (token prefix check before any query)

**Constraints**: every app credential check uses present state (no caching of suspension, coverage or permissions beyond the existing per-request permission cache); installation tokens ≤ 1 h; app credential ≤ 10 min with 60 s skew; logo fetch ≤ 10 s, ≤ 5 redirects, ≤ `LOGO_MAX_SIZE`; integration tests aim for < 2 s each

**Scale/Scope**: 60 functional requirements, 9 user stories; roughly 8 tables, ~25 API routes, ~35 web routes, ~15 templates, 20 audit actions; default limit 100 apps per owner

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The binding rules for this repository are `AGENTS.md` and the guides under `docs/`; the gates below are taken from them.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (`guidelines-backend.md`) | PASS | Permission resolver in `models/perm/access` reads `models/app`; business logic in `services/app`; handlers in `routers` |
| Subpackages singular, snake_case import aliases | PASS | `models/app` (`app_model`), `services/app` (`app_service`) |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | PASS | research R1; API shapes follow GitHub Apps |
| API v1 follows GitHub; structs in `modules/structs`, swagger registered; lists paginate | PASS | [contracts/rest-api.md](contracts/rest-api.md) |
| Avoid migrations unless the alternative is a workaround (`development.md`) | PASS, justified | New persisted entities need tables: one migration creating them and adding two nullable columns. Existing tables `user`, `oauth2_application`, `oauth2_grant`, `protected_branch` are reused unchanged |
| New config options also go to `custom/conf/app.example.ini` and the docs repository | PASS | `[apps]` section; companion docs PR listed as a task |
| No code for theoretical edge cases; ask humans or comment | PASS | Only the spec's edge cases are handled; undecidable points are recorded as "Decided without confirmation" in research |
| Fewest, fastest tests; unit where logic is isolated | PASS | Resolver, JWT validation, permission diff, manifest validation and logo fetch are unit-tested; one integration test file per story; one e2e test |
| No new dependency without justification | PASS | none added |
| Transactions with `db.WithTx`; read-then-write guarded by conditional update or unique index | PASS | one-time code consumed by conditional `DELETE`; one installation per account and two keys per app enforced in-transaction with unique index / count |
| Only `locale_en-US.json` edited | PASS | |
| Modern Go, sizes as multiplications, error prefixes name their function, near-zero comments | PASS (implementation rule) | carried into tasks |

**Post-design re-check (after Phase 1)**: no gate changed. The one structural addition beyond "new feature package" is the route allowlist for app doers in `routers/api/v1`; it is a table plus one `AfterRouting` middleware, uses the route-pattern mechanism already used by `routers/common/blockexpensive.go`, and is required by FR-027. No violations to justify; Complexity Tracking is empty.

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
│   ├── web-routes.md
│   └── events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/apps.go                    # [apps] section, lifetime clamp
├── structs/app.go                     # API request/response structs
└── metrics/collector.go               # + app gauges and counters

models/
├── app/                               # NEW: app, key, installation, installation_repo,
│                                      #      installation_token, manifest, delivery, request, permissions type
├── user/user_extdata.go               # + app doer (installation | user)
├── user/user_system.go                # GetDoerPermissionUser learns the app prefixes
├── perm/access/repo_permission.go     # dispatch to the app resolver
├── perm/access/app_permission.go      # NEW: coverage + effective grant
├── audit/action.go                    # + app:* actions
├── activities/notification.go         # + NotificationSourceAppInstallation
├── git/protected_branch.go            # allowlists accept covering bots
└── fixtures/                          # app fixtures for tests

modelmigration/v29/v370.go             # tables + nullable columns

services/
├── app/                               # NEW: register/update/delete, bot account, keys, install,
│                                      #      suspend, tokens, manifest, logo fetch, events notifier,
│                                      #      delivery queue, notifications, cleanup
├── auth/app_jwt.go                    # NEW: app credential method (app endpoints only)
├── auth/app_token.go                  # NEW: installation token lookup used by Basic/OAuth2
├── auth/oauth2.go, basic.go           # grant of an app client → app-user doer, admin flag cleared
├── oauth2_provider/access_token.go    # app client lifetimes, forced scope, rotation
├── webhook/                           # export signing + client helpers for app deliveries
├── context/package.go                 # packages category
├── cron/tasks_basic.go                # cleanup task
├── user/delete.go                     # refuse while the account owns apps
└── convert/app.go                     # NEW: model → API structs

routers/
├── api/v1/app/                        # NEW: /app, /installation, /app-manifests, /apps, management
├── api/v1/api.go                      # route groups, app-doer allowlist middleware
├── api/v1/app_routes.go               # NEW: the allowlist table
├── api/v1/admin/app.go                # NEW
├── api/v1/swagger/app.go              # NEW
├── api/packages/api.go                # refuse app doers without coverage
├── web/app/                           # NEW: directory, install, manifest
├── web/shared/app/                    # NEW: registration + installation pages shared by user and org settings
├── web/user/setting/, web/org/setting/# thin wrappers
├── web/repo/setting/apps.go           # NEW: repository Apps tab
├── web/admin/apps.go                  # NEW
├── web/auth/oauth2_provider.go        # app consent, forced scope
└── web/web.go                         # routes; app doers only on Git HTTP and LFS

templates/
├── app/                               # directory, app page, install, manifest confirm
├── shared/app/                        # registration form, installation page, deliveries
├── user/settings/, org/settings/      # navbar entries, wrappers
├── repo/settings/apps.tmpl
├── admin/apps/list.tmpl
└── shared/user/ …                     # "via <app>" label where authors are rendered

options/locale/locale_en-US.json       # strings
custom/conf/app.example.ini            # [apps]
web_src/js/features/                   # repository picker on install/selection pages (existing fetch-action patterns)

tests/
├── integration/app_*_test.go          # one file per user story
└── e2e/apps.test.ts                   # install flow
```

**Structure Decision**: The feature is built inside the existing monolith following its layer layout. New code is concentrated in two new packages (`models/app`, `services/app`) and new router sub-packages; changes to existing files are limited to integration points: credential parsing, the permission dispatch, the OAuth2 provider, the webhook helpers, route registration and templates that render authors.

## Design summary

The full reasoning is in [research.md](research.md); this section fixes what the tasks will implement.

### Security invariants (each has a dedicated test)

1. **Key belongs to the app**: an app credential is verified only against keys of the app named in `iss` (FR-011).
2. **Credential separation**: app credential ⇄ `/app*` only; installation and user-to-server tokens never on `/app*` (FR-010).
3. **Present state**: every request re-reads feature flag, app, installation, token/grant; coverage and effective permission are computed at use (FR-024, SC-003).
4. **Minimum of all parties**: effective permission = min(app, installation approval, token narrowing, user's own non-admin access) per category; capped at write (FR-021, FR-026, FR-031).
5. **Default deny**: unlisted API routes, all web routes except Git/LFS, and uncovered packages are closed to app doers; not covered means anonymous (FR-027, FR-032).
6. **Account-scoped selection**: the single writer of `app_installation_repo` checks repository ownership; management routes resolve the installation under the addressed account or answer not found (FR-016, FR-018).
7. **Owner-only management**: app management by the owning user or organization owners; installation management by the account's owners; private apps are not found for anyone else (FR-001, FR-014, FR-018).
8. **Approval before increase**: nothing is written to installations when an app asks for more (FR-050).
9. **Events follow coverage**: recipient selection and the send-time check both use coverage and the event's read permission (FR-036, FR-037, SC-007).
10. **Outgoing requests**: deliveries use the webhook egress policy, logo fetches the security egress policy on every hop; fetched bytes are only ever decoded as an image (FR-047, FR-048, SC-008).
11. **Manifest**: creation only from a same-origin confirmation by the bound user; secrets encrypted under the one-time code; code consumed atomically (FR-043 – FR-046).
12. **Secrets**: private keys never stored; client secret hashed; webhook secret encrypted; none in pages, API objects, delivery records, logs or audit metadata (FR-008, FR-009, SC-011).
13. **Plain text**: all app-supplied strings rendered through template escaping; URLs validated as `http`/`https` before storage and before use as link or redirect target; post-install redirect only to a registered callback (FR-006, FR-019).

### Delivery order (maps to spec priorities)

| Step | Stories | Content |
|---|---|---|
| 1 | — | settings, models, migration, fixtures, permission type |
| 2 | 1 | registration, bot account, keys, user/org settings pages |
| 3 | 2 | directory, install flow, installation pages, repository Apps tab, app request |
| 4 | 3, 4 | app credential, installation tokens, app doer, resolver, allowlist, Git/LFS/packages, suspend/uninstall, admin suspend |
| 5 | 5 | notifier, delivery queue, lifecycle events, deliveries UI, redelivery |
| 6 | 6 | OAuth2 integration, user-to-server doer, "via" label, revoke |
| 7 | 7 | manifest flow, logo fetch |
| 8 | 8 | permission changes, approval, notifications and e-mail, visibility rule |
| 9 | 9 | admin page and API, audit actions, metrics, cleanup, feature switch, branch protection, documentation and swagger |

Steps 1–4 form the P1 milestone and are usable on their own.

### Risks to settle during implementation

- Routes with `{username}` must accept `name[bot]` for author links (research R6).
- Notification list queries must tolerate `repo_id = 0` rows (research R11).
- The allowlist table must be kept in step with the router: a unit test walks the registered API routes and fails on table entries that match nothing.
- Decisions taken without a human (research R7 badge scope, R10 unauthenticated pending manifests, GitHub-compatible manifest field names) should be confirmed at the design-partner review.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
