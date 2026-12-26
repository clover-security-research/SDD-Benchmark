# Implementation Plan: Gitea Apps — installable integrations with their own identity

**Branch**: `001-gitea-apps` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add GitHub-style apps to Gitea: an app is registered by a user or organization, gets a bot account `<slug>[bot]`, is installed by account owners on all or selected repositories, authenticates with an RS256 assertion signed by its private key, and acts through installation tokens (at most one hour) as its bot or through user-acting tokens (eight hours, refreshable) on behalf of a user. It receives one signed event stream for all installations, and can be created from a manifest.

Technical approach (details in [research.md](research.md)):

- New `models/app` and `services/app` packages; UI in Go templates under the existing settings, explore, repository-settings and admin areas; API under `/api/v1` with GitHub-compatible paths.
- The three credentials plug into the existing "doer credential" mechanism (`User.ExtDoerData`) so the API, Git over HTTP, LFS, the package registry and Git hooks all enforce them through the code paths that already enforce scoped tokens, deploy keys and Actions tokens.
- App credentials are fail-closed by four independent layers: a derived token scope, a default-deny route allow-list, a never-admin repository permission computed from current database state on every request, and SQL conditions for lists and searches.
- User-acting tokens reuse the OAuth2 provider; event delivery reuses the webhook sender, its outbound-request policy and its history model; logo fetching uses the instance's egress policy at connect time on every hop.

## Technical Context

**Language/Version**: Go 1.27 (backend); TypeScript, Vue 3 and Tailwind CSS (frontend, built with Vite and pnpm)

**Primary Dependencies**: chi (routing), XORM (database), `github.com/golang-jwt/jwt/v5` (assertions), existing `modules/egress` (outbound policy), `modules/avatar`, `modules/secret`, `services/oauth2_provider`, `services/webhook`, `services/audit`, `services/mailer`. No new dependency.

**Storage**: the instance database through XORM (SQLite, PostgreSQL, MySQL, MSSQL) — ten new tables and one new column, one migration (ID 370); logos in the existing avatar object storage.

**Testing**: Go unit tests next to the code (`go test`), integration tests in `tests/integration` (`make test-integration`), migration test (`make test-migration`), Playwright e2e in `tests/e2e` (`make test-e2e`), Vitest only if a TS module with logic is added.

**Target Platform**: Gitea server (Linux, macOS, Windows), all supported databases; target release 1.29.

**Project Type**: web service with server-rendered UI and REST API (existing monolith).

**Performance Goals**: credential checks add a bounded number of indexed lookups per request (token by hash, installation, app); stop actions effective on the next request (SC-003, within 5 s); 99% of events for covered repositories handed to a reachable app within 10 s (SC-009), using the existing webhook queue workers.

**Constraints**: installation tokens ≤ 1 h, user-acting tokens 8 h by default, assertions ≤ 10 min with 60 s skew; no secret, key or token readable from the database, logs or audit log; logo fetch ≤ 10 s, ≤ 5 redirects, ≤ 1 MB by default, destinations limited by the administrator's outbound-request policy; package dependency direction `cmd → routers → services → models → modules`; no weakening of existing credentials or webhooks.

**Scale/Scope**: up to 100 apps per owner, thousands of installations per instance, selections of thousands of repositories (covered-repository checks are SQL sub-queries, never materialized ID lists); 54 functional requirements, 10 user stories; roughly 25 web pages/partials, 10 API endpoints, 16 audit actions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates. The binding rules for this repository are `AGENTS.md` and the guides under `docs/`; they are used as the gates.

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Verify before claiming (`AGENTS.md`) | PASS — every code fact in research.md was read from this checkout and is referenced | PASS |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | PASS — GitHub Apps is the model for API paths, assertion format, manifest flow, permission acceptance; departures are listed in research.md | PASS |
| Dependency direction and package naming (`docs/guidelines-backend.md`) | PASS | PASS — `models/app` imports no sibling model package that would create a cycle (research D1) |
| GitHub API compatibility, swagger for every route, structs in `modules/structs` (`docs/guidelines-backend.md`) | PASS | PASS — see contracts/rest-api.md |
| Avoid migrations unless needed; new config in `app.example.ini` (`docs/development.md`) | PASS — new persistent entities require tables | PASS — one migration; attribution uses a side table instead of altering `issue`/`comment`/`release`/`review` |
| No code for theoretical edge cases; ask humans when it matters (`AGENTS.md`) | PASS | PASS — judgement calls are marked **Review** in research.md for a maintainer, since nobody was available |
| Fewest, fastest tests; unit tests where isolated (`AGENTS.md`, `docs/testing.md`) | PASS | PASS — research D22 |
| Frontend: Go templates for simple pages, `tw-*` utilities, fetch-action forms (`docs/guidelines-frontend.md`) | PASS | PASS — no Vue component is required |
| Dependencies only when justified (`docs/guidelines-backend.md`) | PASS | PASS — none added |
| Only `locale_en-US.json` is edited (`AGENTS.md`) | PASS | PASS |

No violations; Complexity Tracking is empty.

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
│   ├── webhook-events.md
│   └── web-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/apps.go                     # [apps] section, loaded in loadCommonSettingsFrom
├── structs/app.go                      # API types
├── avatar/                             # always-resize-to-256 variant for logos
└── webhook/type.go                     # member event type

models/
├── app/                                # NEW: app, key, installation, selection, token, manifest,
│                                       #      delivery, request, notice, attribution, permission math
├── user/                               # CreateAppBotUser; ExtDoerData kinds app / app-installation-token / app-user;
│                                       # prefix dispatch in GetDoerPermissionUser; derived scope
├── perm/access/repo_permission.go      # installation and user-acting branches; fail-closed bypass paths;
│                                       # commit-status and metadata checks on Permission
├── repo/repo_list.go                   # DoerTokenRepoCond / DoerTokenAllowsRepo for app doers
├── git/protected_branch.go             # allowlist validation for bots of covering apps
├── activities/notification.go          # NotificationSourceApp, app_notice_id
├── audit/action.go                     # app and installation actions
└── fixtures/                           # only what unit tests cannot create themselves

modelmigration/v29/v370.go              # tables and column (+ test)

services/
├── app/                                # NEW: registration, keys, assertion verification, installation lifecycle,
│                                       #      token issuance, permission-change handling, events and deliveries,
│                                       #      manifest, logo fetch, notices, attribution, cleanup, notifier
├── auth/                               # app-assertion method; installation-token lookup; app-owned OAuth2 grants
├── oauth2_provider/                    # per-application token lifetimes, fixed consent for app clients
├── webhook/                            # event hand-off from PrepareWebhooks; shared sign-send-record routine
├── context/                            # route allow-list guard for app doers; package access for app doers
├── user/, org/                         # deletion rules for accounts owning apps or having installations
├── repository/                         # collaborator notifier calls (member event); refuse bots as collaborators
├── mailer/                             # owner mails for permission changes, requests, deleted apps
├── audit/                              # scoped action sets
├── convert/                            # App, Installation, performed_via_app, app notifications
└── cron/                               # expired tokens, manifests, deliveries

routers/
├── api/v1/api.go                       # auth group order, allow-list guard, route registration
├── api/v1/app/                         # NEW: /app, /installation, /user/installations, /apps, /app-manifests
├── api/v1/swagger/                     # responses and options
├── api/packages/api.go                 # allow-list guard, installation tokens as registry credentials
├── web/web.go                          # feature guard, route registration
├── web/shared/app/                     # NEW: owner-parameterised handlers shared by user and org settings
├── web/user/setting/, web/org/         # thin wrappers for apps and installations
├── web/explore/app.go                  # directory
├── web/app/                            # NEW: app page, install flow, manifest submission and confirmation
├── web/repo/setting/                   # Apps tab; branch-protection candidates
├── web/admin/apps.go                   # list, suspend
└── web/auth/oauth2_provider.go         # consent wording for app clients

templates/
├── shared/app/, user/settings/, org/settings/, explore/, app/, repo/settings/, admin/
├── mail/app/                           # with .devtest.yml previews
└── swagger/                            # regenerated

web_src/js/features/                    # small module for the repository-selection control if templates alone do not suffice
options/locale/locale_en-US.json
custom/conf/app.example.ini
models/activities/statistic.go, modules/metrics/collector.go

tests/
├── integration/app_*_test.go           # credentials on API / Git / LFS / packages, lifecycle, events, manifest, audit
└── e2e/app-install.test.ts
```

**Structure Decision**: the feature is built inside the existing monolith following its layers. Two new packages (`models/app`, `services/app`) hold the entities and logic; everything else extends existing packages at the points where credentials, permissions, webhooks, OAuth2, notifications and audit are already implemented. Web handlers shared by user and organization settings follow the existing owner-parameterised pattern of the OAuth2 application pages (`routers/web/user/setting/oauth2_common.go`).

## Design overview

Entities are in [data-model.md](data-model.md); interfaces in [contracts/](contracts/).

### Credentials and enforcement

| | App assertion | Installation token | User-acting token |
|---|---|---|---|
| Form | RS256 JWT signed by the app | opaque `gtis_…`, stored hashed | OAuth2 access token of the app's client |
| Lifetime | ≤ 10 min | ≤ 1 h (configurable below) | 8 h (configurable), refresh 30 days |
| Acts as | — (app endpoints only) | `<slug>[bot]` | the user, with a "via app" label |
| Reach | own app and installations | covered repositories × min(token, approved, app) permissions | covered repositories × min(user's access, approved, app) permissions; basic profile |
| Stops when | key deleted, app suspended or deleted, feature off | installation suspended or removed, repository leaves it, app suspended or deleted, expiry, revoke, feature off | same as installation, plus grant revoked or user's access reduced |

Enforcement layers (research D5), each of which denies on its own:

1. derived access-token scope, so every existing scope gate applies;
2. default-deny route allow-list for app doers on the API, the package registry and token-authenticated web routes;
3. repository permission from `GetDoerRepoPermission`, recomputed from current installation and app state, never admin; functions that bypass the dispatcher return no access for app doers;
4. repository conditions in list and search queries.

### Security-relevant decisions carried from the spec

| Spec requirement | Realisation |
|---|---|
| FR-008 key must belong to the issuer | keys are looked up through the app named in `iss`, never by fingerprint (D8) |
| FR-020 stop on the next request | state is read at authentication and at permission time; no cached grants (D6) |
| FR-024 increases need acceptance | installations store approved permissions and events; reductions are written through (D10) |
| FR-029 user-acting = intersection | per-unit minimum of the user's own mode and the installation's (D7) |
| FR-035 events respect selection and permissions | selection, approval and category checks before a delivery row is created (D11) |
| FR-040 confirmation not triggerable by another site | cross-site POST only parks the manifest; creation is a same-origin POST behind cross-origin protection (D12). The confirmation page also states that the site at the redirect address will receive the app's credentials |
| FR-044–046 logo fetch | egress policy at connect time on every hop, five redirects, ten seconds, size cap, re-encoded image, enumerated error messages without response content (D14) |
| FR-006, FR-012, FR-041 secrets at rest | hashed tokens and client secret, encrypted webhook secret, private key held encrypted for at most ten minutes in the manifest flow only (D9, D12) |
| FR-051 no secrets in logs | audit metadata is names, IDs and permission maps only (D19) |

### Suggested build order for `/speckit-tasks`

1. Foundation: settings, models, migration, permission math, bot user creation, audit actions.
2. US1 registration and keys → US2 installation → US3 assertion, tokens and enforcement on all surfaces → US4 suspend / uninstall (the P1 slice; shippable as a replacement for machine users).
3. US5 events and deliveries; US6 user-acting tokens and attribution; US7 permission changes and notices.
4. US8 manifest and logo fetch; US9 repository Apps tab, requests, branch protection; US10 admin page, statistics, documentation.

## Open points for maintainer review

Decided here because nobody was available; each is explained in [research.md](research.md).

- D2: bot names contain `[` and `]`; URL escaping of such names must be verified wherever user names are put into paths.
- D11: the `member` event and its collaborator notifier hooks are new; it is delivered to apps only.
- D12: manifest submission stores short-lived rows for anonymous clients.
- D13: a new notification source that is not tied to a repository.
- D15: with *Selected repositories*, packages are limited to those linked to a selected repository.
- D9: reuse of `modules/secret` (no integrity protection) for secrets that must be recoverable.
- The eight departures from the PRD listed in the spec's Assumptions remain subject to confirmation by the PRD author.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
