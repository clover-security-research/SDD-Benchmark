# Implementation Plan: Gitea Apps

**Branch**: 001-gitea-apps | **Date**: 2026-12-22 | **Spec**: specs/001-gitea-apps/spec.md

**Input**: Feature specification for installable integrations with independent identities.

## Summary

Add native Gitea Apps with owner-managed registration, bot identities, manifest setup, account installations, short-lived app and installation credentials, user authorization, scoped API access, app webhooks, auditing, and repository protection integration. Use Gitea's Go, XORM, API, OAuth, queue, storage, and template conventions. Keep app policy and credential context in a focused app domain, then enforce that context at existing repository, API, Git/LFS, package, and status/check authorization boundaries.

## Technical Context

**Language/Version**: Go 1.27; TypeScript with Vue 3; Go HTML templates.

**Primary Dependencies**: Existing chi router, XORM, Gitea OAuth2 provider, github.com/golang-jwt/jwt/v5, webhook event/queue and egress packages, avatar/object storage, and existing frontend libraries. No new dependency is planned.

**Storage**: XORM models on SQLite, PostgreSQL, MySQL, and MSSQL; existing avatar storage for bot/app logos; queued webhook delivery state and payloads in the database.

**Testing**: Go unit and integration tests, frontend Vitest where UI behavior is interactive, and Playwright e2e for registration, installation, suspension, and access review. Migration coverage follows the repository migration test workflow.

**Target Platform**: Gitea server deployments supported by the repository.

**Project Type**: Go web service with TypeScript/Vue and Go-template frontend.

**Performance Goals**: No throughput or latency target is defined in the spec. App identity validation and token lookup must remain bounded per request; manifest logo retrieval is capped at 10 seconds and 1 MB, with at most five redirects.

**Constraints**: Keep the existing API v1 stable; do not store app private keys after one-time disclosure; store access credentials as hashes; check installation/app active state when authenticating so suspension takes effect immediately; enforce repository and permission ceilings across every supported credential path; retain cross-database XORM compatibility.

**Scale/Scope**: Seven user stories and 25 functional requirements; default maximum of 100 registered apps per owner, two active app keys, one-hour maximum installation credential lifetime, ten-minute app authentication and manifest exchange lifetimes, and eight-hour user tokens with refresh up to 30 days.

## Constitution Check

The checked-in constitution file is still the Spec Kit placeholder and defines no ratified project principles. No constitution gate can be evaluated from it. The repository guidance supplies these applicable design gates:

| Gate | Result | Design evidence |
|---|---|---|
| Preserve dependency direction | PASS | New models, services, routers, and UI follow the existing models → services → routers layering. |
| Keep database support portable | PASS | New persisted entities use registered XORM models and append-only migrations; no database-specific SQL is planned. |
| Preserve public API conventions | PASS | New JSON structs are placed in modules/structs and registered in Swagger; existing API v1 response shapes are not changed. |
| Enforce credential limits at all entry points | PASS, implementation gate | App context is checked in shared authorization paths and the supported API, Git/LFS, package, status, and check operations. |
| Avoid unnecessary dependencies | PASS | Existing Go JWT, OAuth, queue, storage, and web frameworks cover the planned work. |

No unresolved clarification remains in the technical context. The security-sensitive enforcement inventory remains an implementation acceptance gate and is recorded in research.md.

## Project Structure

### Documentation

- specs/001-gitea-apps/plan.md
- specs/001-gitea-apps/research.md
- specs/001-gitea-apps/data-model.md
- specs/001-gitea-apps/quickstart.md
- specs/001-gitea-apps/contracts/apps-api.yaml

### Source Code

- models/app/: app, key, installation, installation repository, credential, authorization, manifest exchange, delivery, and check-run persistence.
- services/app/: registration and manifest flow, owner authorization, installation and credential issuance, permission evaluation, webhook scheduling, and check-run operations.
- services/auth/: authentication integration and app-context attachment to request identities.
- models/user/ and models/perm/access/: persistent bot identity and repository access integration.
- models/auth/ and services/oauth2_provider/: existing user authorization and refresh-flow integration.
- models/webhook/ and services/webhook/: event payload reuse, app installation fanout, queued delivery, retries, and delivery history.
- models/git/ and routers/api/v1/repo/: app-aware commit status/check behavior and branch-protection integration.
- routers/api/v1/app/ and modules/structs/: app-facing API routes and JSON contracts; routers/api/v1/api.go and routers/api/v1/swagger/: route registration and Swagger.
- routers/web/app/ and routers/web/web.go: public app directory, manifest review, owner management, installation, repository request, and site-admin views.
- templates/app/ and web_src/js/features/apps/: server-rendered pages and focused frontend behavior.
- modules/setting/ and custom/conf/app.example.ini: Apps enabled, user registration, owner app limit, and installation token lifetime options.
- models/audit/, services/audit/, and modules/locale/: app, key, installation, repository selection, and token audit actions and user-visible strings.
- modelmigration/migrations.go and the current modelmigration/v* directory: schema migration registration.
- tests/integration/, web_src/js/**/__tests__/, and tests/e2e/: access-control, lifecycle, UI, and end-to-end validation.

**Structure Decision**: Extend the existing Gitea monolith by adding a focused app model/service/router domain, with shared authorization and event paths receiving app-specific context. Keep the API under v1 and use the existing web route, template, frontend, audit, settings, and migration structure. The first-class check-run behavior is included because the repository currently exposes commit statuses but no check-run model/API.

## Design Gates After Phase 1

- PASS: App and installation data have explicit ownership, status, and repository selection; app keys and access tokens do not retain private token material.
- PASS: User authorization reuses the existing OAuth interaction and refresh support while adding app/install constraints to request authorization.
- PASS: Installation tokens keep an immutable permission/repository grant snapshot for their lifetime; active/suspended/deleted app and installation state is checked on use so suspension and removal revoke access immediately.
- PASS: App event deliveries have installation context, persisted status, and redelivery, while reusing existing event payloads, queue conventions, and outbound egress policy.
- PASS: Permission enforcement and repository-selection checks are centralized and audited against API, Git/LFS, package, commit-status, and check-run operations.
- PASS: App bot accounts are persistent UserTypeBot users, not synthetic negative-ID system actors; existing login prohibition and non-individual seat counting are preserved.
- PASS: Callback destinations are exact registered URI matches, and remote logo downloads use bounded response handling and the repository egress policy.

## Complexity Tracking

No constitution violation requires an exception. The app domain, additional token context, app delivery history, and check-run persistence are required to meet the distinct identity, installation-scoped access, lifecycle stop, and check-writing requirements in the specification.
