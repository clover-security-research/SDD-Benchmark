# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Apps are registered integrations with their own bot account and key. Account owners install them on chosen repositories; they work through one-hour installation tokens or on behalf of a user, and receive one event stream.

The plan extends mechanisms Gitea already has: `ExtDoerData` carries the credential, `GetDoerRepoPermission` resolves it from the database on each check, the OAuth2 provider issues user tokens, and the webhook queue delivers events. App credentials are refused everywhere except on surfaces that opt in.

## Technical Context

**Language/Version**: Go 1.27, TypeScript

**Primary Dependencies**: chi, XORM, `golang-jwt/jwt/v5`, Prometheus client; Go templates, Fomantic-UI, Tailwind. No new dependencies.

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM; logos in the existing avatar storage

**Testing**: `go test`, integration tests in `tests/integration`, migration tests, Vitest, Playwright

**Target Platform**: Gitea server on all supported platforms, including several instances sharing one database

**Project Type**: Web application, server-rendered, with REST API

**Performance Goals**: 95% of events first sent within 10 seconds (SC-008). Resolving a credential adds one indexed, joined query per permission check.

**Constraints**: Suspension and revocation apply to the next request; existing credentials and webhooks behave as before (SC-011); logo download at most 10 seconds and 1 MB

**Scale/Scope**: 11 user stories, 61 requirements, 10 new tables; 100 apps per owner, 500 repositories per narrowed token

No open clarifications. Items marked **PRD-check** need the PRD, which is not in the repository ([R-0](research.md#r-0-the-prd-is-not-available)).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The binding rules are in `AGENTS.md` and `docs/`:

| Gate | Before research | After design |
|---|---|---|
| Dependencies only `cmd → routers → services → models → modules` | pass | pass; `models/app` does not import `models/perm/access`, and `models/repo` uses table names in subqueries as it does today |
| Prior art checked | pass | pass, [R-1](research.md#r-1-prior-art) |
| GitHub-compatible API where possible | pass | pass; `performed_via_app` deviates for its name ([R-18](research.md#r-18-via-app-attribution)) |
| Transactions, and locks or conditional updates for read-then-write | pass | pass, [R-10](research.md#r-10-installation-tokens), [R-14](research.md#r-14-consent), [R-16](research.md#r-16-manifest-submission) |
| No unneeded migrations, dependencies or edge-case code | pass | pass; two migrations, none avoidable |
| Fewest, fastest tests that cover the behavior | pass | pass, see Testing |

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
│   ├── webhooks.md
│   ├── manifest.md
│   └── web-ui.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
models/
├── app/                         # NEW: app, key, installation, token, manifest, request; coverage queries
├── user/user_extdata.go         # app credential kinds; user_system.go, user.go: decoding, app bot type
├── perm/access/                 # app_permission.go (NEW resolver); repo_permission.go
├── repo/repo_list.go            # covered-repository conditions
├── packages/                    # package filter from context
├── git/protected_branch.go      # allowlists; models/issues/review.go: official reviews
├── auth/oauth2.go               # app_id, hidden from ordinary lists
├── webhook/                     # app_id, app fields on tasks
├── activities/                  # notification sources
└── audit/action.go
modelmigration/v29/              # v370.go, v371.go
modules/
├── setting/app.go               # NEW
├── structs/app.go               # NEW: API objects; hook.go: payloads
├── avatar/, egress/policy/      # 256x256 helper, public-address helper
├── repository/push.go           # PusherExtDoerData
└── webhook/type.go              # member and lifecycle events
services/
├── app/                         # NEW: registration, keys, JWT, installation, consent, tokens, manifest, logo
├── auth/                        # token resolution in basic.go and oauth2.go; app_jwt.go (NEW)
├── oauth2_provider/             # lifetimes, refresh token tracking
├── webhook/                     # app_event.go (NEW); deliver.go
├── packages/auth.go, lfs/       # embedded credentials
├── org/, repository/, user/     # member event, transfer and deletion cleanup, account deletion guard
├── mailer/, uinotification/, notify/, audit/, cron/, convert/
routers/
├── api/v1/api.go                # appAccess annotations and check; app/ (NEW handlers); swagger/
├── api/packages/                # filter middleware, app branch
├── web/web.go                   # AllowApp, sessionless manifest route
├── web/app/, web/admin/, web/shared/app/, web/repo/setting/
└── web/repo/githttp.go, routers/private/hook_pre_receive.go
templates/                       # app/ (NEW), user, org, repo and admin settings, mail/
web_src/js/features/app.ts       # NEW
options/locale/locale_en-US.json, custom/conf/app.example.ini
tests/integration/app_*_test.go, tests/e2e/app.test.ts
```

**Structure Decision**: Existing layout. New domain code goes to `models/app` and `services/app`; every other change is made where the behavior already lives, so checks are not duplicated.

## Delivery Order

Each phase can be merged on its own. `[app] ENABLED` defaults to `false` until phase 4 is complete, so an app can never be installed on a version that cannot stop it.

| Phase | Contents | Stories | Requirements |
|---|---|---|---|
| 0. Closed foundation | settings, tables, app bot type and its guards, credential kinds, default refusal on every surface, resolver, list and search conditions, async pusher data | all | FR-003, FR-004, FR-022, FR-057 |
| 1. Register | app forms, keys, secrets, JWT authentication, `GET /app` | US1 | FR-001, FR-002, FR-005–FR-010 |
| 2. Install | app page, review, selection, directory, management API | US2 | FR-011–FR-015, FR-018, FR-019 |
| 3. Tokens | issue, narrow, revoke; REST annotations, Git, LFS, packages | US3 | FR-021, FR-023–FR-028, FR-055, FR-060 |
| 4. Stop | suspend, uninstall, instance-wide suspension, cleanup on transfer and deletion | US4 | FR-029–FR-032 |
| 5. User tokens | OAuth2 integration, refresh tokens, attribution | US5 | FR-033–FR-038 |
| 6. Events | fan-out, check before sending, lifecycle, redelivery, `member` | US6 | FR-039–FR-044 |
| 7. Consent changes | diff, notifications, email, approve and decline | US7 | FR-016, FR-017 |
| 8. Manifests | submission, draft, logo, exchange | US8 | FR-045–FR-051 |
| 9. Oversight | repository tab, requests, allowlists, admin list, metrics, documentation | US9–US11 | FR-020, FR-052–FR-054, FR-056, FR-061 |

Until phase 7, changing permissions of an installed app must already not widen installations: phase 2 stores approved permissions separately, and additions simply stay inactive. Logo upload (FR-048) ships with phase 1; download by URL with phase 8. FR-058 (API) and FR-059 (audit) are delivered with the feature they belong to.

## Security-Critical Points

Reviewers should check these first. Each was found in the current code and would break a requirement if missed.

1. Scope checks treat "no scope" as full access ([R-3](research.md#r-3-deny-by-default)).
2. Git over HTTP skips permissions for public repositories, and issue search adds all public issues ([R-8](research.md#r-8-anonymous-access-and-refused-tokens), [R-6](research.md#r-6-lists-and-search)).
3. Container and Conan logins exchange a token for one valid 24 hours ([R-7](research.md#r-7-packages)).
4. Push processing forgets the credential and acts with the user's full rights ([R-9](research.md#r-9-work-done-after-the-request)).
5. Posters may edit their own items regardless of permission; merge allowlists skip the write check ([R-4](research.md#r-4-two-values-per-check-grant-and-effective-permission), [R-5](research.md#r-5-operations-that-cross-categories-or-repositories)).
6. App rows in `webhook` and `oauth2_application` look like instance-wide entries unless excluded ([R-15](research.md#r-15-events), [R-12](research.md#r-12-user-tokens-reuse-the-oauth2-provider)).
7. The key must belong to the issuer, checked before verification ([R-11](research.md#r-11-app-jwt)).
8. Site administrators pass existing organization owner checks ([R-14](research.md#r-14-consent)).

Tests that cover each point (`tests/integration/` unless a path is given):

| Point | Tests |
|---|---|
| 1 | `TestAppAPISweep` over all operations in the Swagger file |
| 2 | `TestAppGitOverHTTP`, `TestAppCoverage` (issue search), `TestAppInstallationToken` (public repository) |
| 3 | `TestAppSuspend`: registry and LFS tokens are checked for every way of ending access, Conan tokens for suspension and revocation |
| 4 | `TestAppUserToken/CommitReference` |
| 5 | `TestAppUserToken/OwnItemsNeedWrite`, `TestAppProtectedBranch/Merge` |
| 6 | `models/webhook` `TestWebhookOfApp`, `models/auth` `TestOAuth2ApplicationOfApp` |
| 7 | `services/auth` `TestVerifyAppJWT` |
| 8 | `TestAppRegister/Organization`, `TestAppInstall`, `TestAppUserToken/SiteAdministrator` |

## Testing

- **Unit**: permission resolver as a table over user role, grant and coverage; JWT validation; manifest validation; coverage rules; encoding of credentials; event-to-permission map.
- **Route sweep** (integration): iterate over the operations in the generated Swagger file. A metadata-only token must get no success outside the metadata list, and a token with all permissions must get 403 on every operation missing from the contract. This keeps SC-004 true for routes added later.
- **Surfaces** (integration): covered private, uncovered private and uncovered public repository on REST, Git, LFS, and each package registry type.
- **Immediacy** (integration): one test per way of ending access (suspend, uninstall, key deletion, revocation, selection, transfer, instance suspension, feature switch), checked with an installation token, a user token, a registry token and an LFS token.
- **Concurrency**: manifest exchange, refresh token reuse, and token issue during suspension each have exactly one permitted outcome.
- **Outgoing requests**: logo redirect to a denied address, denied and unresolvable names giving the same message, slow and oversized bodies.
- **Migration**: 370 and 371 on all databases.
- **e2e**: register, install, suspend; manifest confirmation. Two tests.

## Risks and Open Items

| Item | Handling |
|---|---|
| PRD lists unavailable | reconcile everything marked **PRD-check** before phase 1 is merged; the spec's nine changes to the PRD also await confirmation by product and engineering |
| Package queries that bypass the filter | per-registry test; new query functions must take the filter |
| Other delayed work that stores only a user id | explicit review task in phase 0 |
| Feature freeze on 5 February 2027 | phases 0–4 are the minimum product; 5–9 can move individually |
| New columns on large tables (`comment`, `issue`) | constant defaults only; mention in release notes |
| Configuration documentation | companion pull request in the documentation repository |
| Success criteria SC-009 and SC-010 | measured with design partners, not by this implementation |

## Complexity Tracking

No gate violations.
