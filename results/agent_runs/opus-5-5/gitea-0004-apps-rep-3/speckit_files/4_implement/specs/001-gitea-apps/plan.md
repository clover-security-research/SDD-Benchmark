# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Gitea Apps add an installable integration with its own non-human identity, modelled on GitHub Apps so existing integrations port with configuration changes:

- **Registration**: a user or organization registers an app. Gitea creates a `<slug>[bot]` account, client credentials (backed by an OAuth2 application) and up to two RSA keys.
- **Installation**: account owners install the app on all or selected repositories.
- **Credentials**: the app authenticates with an RS256 App JWT and exchanges it for one-hour installation tokens that act as the bot. User-to-server tokens issued through the existing OAuth2 provider act as a user, limited to the intersection of the user's and the installation's permissions.
- **Events**: one subscription fans out through the existing webhook queue with an `installation` object.
- **Owner controls**: suspend and uninstall cut access immediately, admins can suspend instance-wide, and permission increases wait for owner acceptance.

The core technical approach (research R1): new `ExtDoerData` credential kinds plus one new branch in `access_model.GetDoerRepoPermission`. As a result, the REST API, Git over HTTP, LFS, the git hooks and the package registry all enforce the same token limits without per-router checks.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), TypeScript, Vue 3 and Go HTML templates for the UI.

**Primary Dependencies**:

- Already present: chi router, XORM, `github.com/golang-jwt/jwt/v5` (App JWT verification), `modules/egress` (outbound host policy), `modules/secret` (secret encryption), `modules/avatar` (image resize), the webhook queue (`services/webhook`) and the OAuth2 provider (`services/oauth2_provider`).
- No new third-party dependencies.

**Storage**:

- SQL through XORM on SQLite, MySQL, PostgreSQL and MSSQL. Seven new tables plus columns on `webhook`, `hook_task`, `issue`, `comment`, `release` and `review`, added by migration 370 (`modelmigration/v29/v370.go`).
- Logos are stored in `storage.Avatars`.
- Short-lived manifest drafts are kept in `modules/cache`.

**Testing**:

- Go unit tests next to the code (`models/app`, `services/app`, `models/perm/access`).
- Integration tests in `tests/integration/app_*_test.go`.
- One Playwright e2e test, `tests/e2e/apps.test.ts`.
- `make test-migration`.

**Target Platform**: The Gitea server (Linux, macOS and Windows builds), with a browser UI and a REST API.

**Project Type**: A web service (monolith). The backend is layered as `routers → services → models → modules`, with server-rendered templates and small TS modules.

**Performance Goals**:

- Token checks add at most one indexed join per request. PBKDF2 runs once per token through `TokenCache`.
- App deliveries have the same latency as repository webhooks (SC-006).
- JWT verification needs one key lookup.

**Constraints**:

- Suspension and revocation are effective on the very next request (SC-003).
- No credential with repository access lives longer than 8 h; installation tokens last ≤ 1 h and App JWTs ≤ 10 min (SC-004).
- Tokens never exceed the selection or permissions (SC-005).
- The API stays GitHub-compatible (SC-008).
- The migration is safe on all four databases.

**Scale/Scope**:

- Up to 100 apps per owner, and installations on many organizations.
- *All repositories* installations on organizations with thousands of repositories. This is the reason for the `AllRepos` flag instead of per-token repository rows (R4).
- About 10 user stories and 50 functional requirements, spanning models, services, the API, the web UI, mail and the webhooks.

There are no open `NEEDS CLARIFICATION` items; every unknown is resolved in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the project's binding rules are taken from `AGENTS.md` and the `docs/` guidelines it names. These are the gates:

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Layering `cmd → routers → services → models → modules`, plural top-level / singular subpackages (`guidelines-backend.md`) | PASS | PASS: `models/app`, `services/app`, `routers/api/v1/app`, `routers/web/...`; models never import services |
| G2 | GitHub API compatibility; request and response structs in `modules/structs`, registered in swagger; pagination with `X-Total-Count`; POST 201, PUT/DELETE 204, PATCH 200 (`guidelines-backend.md`) | PASS | PASS: [contracts/rest-api.md](./contracts/rest-api.md) uses GitHub paths and fields; `make generate-swagger` is in the tasks |
| G3 | Migrations only when needed, partial syncs use `SyncWithOptions(IgnoreDrop…)`, indexes declared on the models, XORM gotchas (zero values, no unconditioned `Update`, MSSQL TEXT conditions) (`guidelines-backend.md`, `development.md`) | PASS | PASS: one migration (370). Lookups use varchar columns, not TEXT. Key-count and manifest-code races are guarded by conditional `UPDATE`/`DELETE` |
| G4 | New config options documented in `app.example.ini`, plus a cheat-sheet companion PR (`development.md`) | PASS | PASS: [contracts/configuration.md](./contracts/configuration.md) |
| G5 | Templates render prepared struct data, no complex logic; frontend uses `tw-*` / `flex-*` helpers, `fetch-action.ts`, `!` over `?.` (`guidelines-frontend.md`, `AGENTS.md`) | PASS | PASS: pages are Go templates; TS is limited to the repository picker and the permission diff toggle |
| G6 | Fewest, fastest tests; unit tests where possible; integration tests < 2 s, e2e < 4 s, waiting on deterministic conditions (`testing.md`, `AGENTS.md`) | PASS | PASS: see the test strategy below |
| G7 | No code for theoretical edge cases; ask or comment when unsure (`AGENTS.md`) | PASS | PASS: every judgement call is recorded in research.md with its reason (for example R4 no created-time check, R14 in-app via settings banner) |
| G8 | Only `locale_en-US.json` edited; new `.go` files carry a 2026 copyright; error prefixes name the function; sizes written as multiplications (`AGENTS.md`) | PASS | PASS: applies to all new files (for example `1 * 1024 * 1024` for the logo size default) |
| G9 | Security: no secret readable in clear from the DB; hashes for tokens; outbound requests through the egress policy; CSRF on state changes | PASS | PASS: R3, R9, R12, R13 |

No violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── authentication.md
│   ├── rest-api.md
│   ├── webhooks.md
│   ├── web-ui.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/apps.go                     # [apps] section (R16)
├── structs/app.go                      # API option/response structs
├── webhook/type.go                     # + installation, installation_repositories, member events
└── avatar/avatar.go                    # + fixed-size (256) processing helper for logos

models/
├── app/                                # NEW package
│   ├── app.go                          # App CRUD, slug, owner limit, listing incl. install counts
│   ├── permissions.go                  # AppPermissions, Min/Covers/Diff/ToAccessTokenScope
│   ├── key.go                          # AppKey, ≤2 guard, lookup by (app, fingerprint)
│   ├── installation.go                 # Installation, repos, coverage queries, suspension
│   ├── installation_token.go           # hashed tokens, validation join, cleanup
│   ├── manifest_code.go                # single-use codes
│   ├── installation_request.go
│   └── main_test.go, *_test.go
├── user/user_extdata.go                # extDoerAppInstallationToken, extDoerAppUser, GetDoerViaAppID
├── user/user_system.go                 # GetDoerPermissionUser decodes new kinds
├── user/user.go                        # IsAppBot()
├── perm/access/repo_permission.go      # app branches in GetDoerRepoPermission, metadataRead, CanWriteCommitStatus
├── perm/access/app_permission.go       # NEW: installation & user-to-server permission computation
├── webhook/webhook.go, webhook_system.go, hooktask.go   # app_id / installation_id, exclusions
├── git/protected_branch.go             # updateUserWhitelist accepts covering app bots
├── issues/{issue,comment,review}.go, repo/release.go    # via_app_id
├── auth/oauth2_list.go                 # exclude app-owned OAuth2 applications
└── audit/action.go                     # new app actions (R18)

modelmigration/
├── migrations.go                       # newMigration(370, "Add Gitea Apps tables", v29.AddGiteaApps)
└── v29/v370.go (+ v370_test.go)

services/
├── app/                                # NEW package
│   ├── app.go                          # create (bot user, OAuth2 app, webhook row) / update / delete
│   ├── key.go                          # RSA generation, PEM once
│   ├── jwt.go                          # App JWT verification (R6)
│   ├── installation.go                 # install, selection change, suspend, uninstall, accept, lifecycle events
│   ├── token.go                        # issue/narrow/revoke installation tokens, audit
│   ├── manifest.go                     # parse/validate manifest, create, code exchange
│   ├── logo.go                         # egress-checked download, ≤5 redirects, 10 s, size limit (R12)
│   ├── notifier.go                     # repo delete/transfer, member events → installations
│   └── *_test.go
├── auth/app_token.go                   # installation-token + app user-token resolution used by Basic and OAuth2 methods
├── auth/basic.go, oauth2.go            # call the above
├── oauth2_provider/access_token.go     # app grant lifetimes
├── webhook/app.go                      # fan-out per installation, installation object injection, app secret signing
├── webhook/webhook.go, deliver.go      # call app fan-out; app hooks in Deliver
├── context/package.go                  # package access for app tokens (R10)
├── mailer/mail_app.go                  # permission change & app request mails
├── issue/, release/, pull/             # set via_app_id from doer
├── user/delete.go, org/org.go, org/team.go, org/user.go, repository/{delete,transfer}.go  # lifecycle hooks (R17)
├── notify/notifier.go (+null, notify.go)  # OrgMemberAdded/Removed for member events
└── cron/tasks_extended.go              # delete expired installation tokens & manifest codes

routers/
├── api/v1/api.go                       # route registration, appJWTAuth, reqCommitStatusWriter
├── api/v1/app/                         # NEW: /app/**, /installation/**, /app-manifests, /apps/{slug}
├── api/v1/user/app.go, org/app.go      # owner app & installation management
├── api/v1/repo/app.go                  # repo installations & requests
├── api/v1/admin/app.go                 # admin list & suspend
├── api/v1/swagger/app.go, options.go   # swagger registrations
├── web/web.go                          # routes (contracts/web-ui.md)
├── web/user/setting/apps_common.go     # shared owner handlers (user + org)
├── web/user/setting/apps.go, installations.go
├── web/org/setting_apps.go, setting_installations.go
├── web/app/                            # NEW: public app page, install flow, manifest
├── web/explore/app.go                  # directory
├── web/repo/setting/apps.go, protected_branch.go
└── web/admin/apps.go

templates/
├── user/settings/apps*.tmpl, installations*.tmpl, navbar.tmpl
├── org/settings/apps*.tmpl, installations*.tmpl, navbar.tmpl
├── app/{view,install_account,install_consent,manifest_confirm}.tmpl
├── shared/app/{form,permissions,deliveries}.tmpl
├── explore/apps.tmpl, explore/navbar.tmpl
├── repo/settings/apps.tmpl, navbar.tmpl, protected_branch.tmpl
├── admin/apps.tmpl, admin/navbar.tmpl
├── shared/user/via_app.tmpl            # "via <app>" label used in issue/comment/review/release views
└── mail/app/{permissions_changed,app_requested}.tmpl

web_src/js/features/app-install.ts      # repository picker on the consent/installation page
options/locale/locale_en-US.json        # all new strings
custom/conf/app.example.ini             # [apps]

tests/
├── integration/app_test.go, app_installation_token_test.go, app_webhook_test.go,
│   app_user_token_test.go, app_manifest_test.go
└── e2e/apps.test.ts
```

**Structure Decision**: This follows Gitea's existing single-repository monolith layout. The feature gets its own `models/app` and `services/app` packages, as plural top level with singular subpackages, and connects to existing extension points instead of new frameworks:

- `ExtDoerData` and `GetDoerRepoPermission` for permissions
- the webhook queue for deliveries
- the OAuth2 provider for user tokens
- `modules/egress` for outbound requests
- `services/audit` for audit events
- the notifier for lifecycle events

## Implementation phases (for /speckit-tasks)

1. **Foundation**: settings; `models/app` and migration 370; `AppPermissions`; `IsAppBot`; new `ExtDoerData` kinds; swagger structs.
2. **Story 1 (P1)**: app CRUD with bot, OAuth2 app and webhook row; keys; owner UI and API; PAT refusal for app bots; audit.
3. **Story 2 (P1)**: directory, public page, install consent, selection, callback redirect, installation management, repository Apps tab and requests, lifecycle hooks (R17).
4. **Story 3 (P1)**: App JWT middleware; `/app/**` endpoints; token issue, narrowing and revocation; auth-chain resolution; the permission branch; package and org-member access; the `reqCommitStatusWriter` change.
5. **Story 4 (P1)**: suspension and uninstall for installations and apps, admin page, token deletion on suspend.
6. **Story 5 (P2)**: webhook fan-out, payload injection, app secret signing, lifecycle and `member` events, deliveries UI and API.
7. **Story 6 (P2)**: user-to-server tokens (intersection branch, lifetimes, list exclusion), `via_app_id` and its rendering.
8. **Story 7 (P2)**: manifest receive, confirm and create, code exchange, logo download.
9. **Story 8 (P3)**: pending permissions, acceptance, **Updated** marks, mail.
10. **Story 9 (P3)**: branch-protection pickers and validation, status checks.
11. **Story 10 (P3)**: `ENABLED` and `ALLOW_USER_APPS` gating everywhere, admin list.
12. **Polish**: locale strings, `app.example.ini`, `make fmt lint-go lint-js lint-templates generate-swagger`, screenshots for the PR.

## Test strategy

- **Unit tests**:
  - `AppPermissions` math and scope derivation.
  - JWT verification: wrong `kid`/`iss` pairing, lifetime over 10 minutes, 60 s skew, deleted key.
  - Token hashing and validation join.
  - Coverage intersection, including transfer and selection changes.
  - `GetDoerRepoPermission` for both new doer kinds, including the user-to-server intersection.
  - Manifest validation.
  - Logo download with an `httptest` server: redirect limit, blocked host, size limit, error without body.
- **Integration tests**, one per story group with shared setup, each under 2 s:
  - API management.
  - Token on the API, Git HTTP push to a protected branch with the allowlist, LFS and package upload.
  - Suspension.
  - Webhook fan-out and signature with a test receiver.
  - User token intersection and the `via_app` field.
  - Manifest single exchange.
- **E2E**: one Playwright flow (register an app, install it with selected repositories, see the installation), using semantic locators, under 4 s.
- **Migration**: `make test-migration`, plus a `v370_test.go` that checks the tables and columns exist.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
