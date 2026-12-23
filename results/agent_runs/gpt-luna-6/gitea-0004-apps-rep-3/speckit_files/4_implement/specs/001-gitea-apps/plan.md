# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Add a first-party Apps domain with owner-managed app registrations, non-interactive bot identities, installation grants, signed app authentication, short-lived installation and user credentials, event deliveries, and administration. Keep it distinct from existing OAuth2 applications while reusing Gitea's user identity, authentication context, permission checks, webhook queue, audit, storage, and UI patterns. Use GitHub App conventions for the app-facing handshake and narrowed installation credentials, with Gitea API and webhook conventions where they already exist. See [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27; TypeScript with Vue 3; Go HTML templates.

**Primary Dependencies**: chi routers, XORM/database layer, existing OAuth2/JWT and token-authentication code, existing egress and storage abstractions, Vue 3, Tailwind `tw-*` utilities, and Gitea's webhook and audit services. Prefer current dependencies; add a crypto or image dependency only if existing packages cannot meet a required behavior.

**Storage**: XORM models in the configured Gitea database; schema changes registered through `models/db` and added to `modelmigration/`; logos stored through Gitea's configured storage abstraction. Support SQLite, MySQL, PostgreSQL, and MSSQL behavior.

**Testing**: Go unit and integration tests, migration tests, frontend Vitest tests for interactive UI, and focused Playwright coverage for owner/install flows. Keep validation aligned with [docs/testing.md](../../docs/testing.md).

**Target Platform**: Gitea's existing self-hosted web service and supported database/storage configurations.

**Project Type**: Existing Go web application with a Vue/TypeScript frontend and server-rendered templates.

**Performance Goals**: The spec defines no throughput or latency target. Keep credential lookup and installation access indexed, avoid repository-wide scans for each request, and enqueue webhook deliveries asynchronously using the existing queue pattern.

**Constraints**: Enforce owner and installation boundaries in shared services, then preserve them across API, Git over HTTP, LFS, and package access. Treat app disabling, app suspension, installation suspension, key removal, credential revocation, and uninstall as distinct states with the expiry behavior defined in the spec. All migrations and queries must work on supported databases. Logo and webhook URL requests must use the configured egress protections.

**Scale/Scope**: Default to at most 100 registered apps per owner, two active keys per app, installation credentials of at most one hour, app-auth JWTs of at most ten minutes, user credentials of at most eight hours, refresh capability of at most 30 days, and logo retrieval of at most ten seconds/one megabyte. Installed-account and repository counts are not specified; queries must be paginated and indexed.

## Constitution Check

The repository constitution file contains only the Spec Kit placeholder principles and no ratified project-specific gates. Apply repository guidance instead: retain the Go dependency direction (`routers → services → models → modules`), use XORM models and migrations, keep complex logic out of templates, use typed API request/response structs and Swagger, and preserve current OAuth2 behavior. These constraints are compatible with the proposed design.

**Gate result before research**: PASS. No constitution violation is identified. This feature crosses multiple existing application surfaces because its requirements explicitly cover API, Git, LFS, packages, webhooks, and administration; it remains one modular feature in Gitea's existing application rather than introducing another project or service.

**Gate result after design**: PASS. The design uses the existing application, separates app-specific models and services, and routes enforcement through existing authentication and permission seams. No separate service, framework, or unsupported storage layer is required.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    ├── authentication.md
    └── webhooks.md
```

### Source Code (repository root)

```text
models/app/                    # App, keys, installations, grants, conversions, deliveries
models/user/                   # App bot identity and doer credential context integration
models/audit/                  # App and installation audit action definitions
modelmigration/                # Next schema migration and migration tests
modules/setting/               # Apps configuration; app.example.ini companion settings
models/system/                 # Dynamic administrator config values for feature enablement
services/app/                  # Registration, manifest, key, install, credential, and lifecycle logic
services/auth/                 # App JWT/token authentication integration
services/context/              # Shared installation repository and permission enforcement
services/oauth2_provider/      # App user authorization-code and refresh-token integration
services/webhook/              # App event mapping, signed deliveries, retry dispatch
modules/structs/                # Typed API v1 request/response contracts
routers/api/v1/app/            # App, installation, and token-exchange API handlers
routers/api/v1/swagger/         # Swagger registration for the new API structs
routers/web/app/               # Registration, directory, install review, and management pages
routers/web/admin/apps.go      # Site Apps administration, enablement, and aggregate measures
routers/web/auth/              # App user-consent and OAuth callback integration
templates/app/                 # Server-rendered app pages and forms
templates/admin/apps/           # Site Apps administration page
web_src/js/features/app/       # Vue/TypeScript for interactive repository selection and manifest preview
tests/integration/             # Cross-surface authorization and lifecycle scenarios
tests/e2e/                     # Owner consent/install/manage flows
```

**Structure Decision**: Extend the existing modular monolith. Put persisted domain rules in `models/app` and orchestration in `services/app`; handlers translate HTTP/UI inputs and call services. Add a credential kind to the current doer context and centralize grant intersection in shared permission services, with explicit hooks at Git HTTP, LFS, and packages. Preserve API v1's typed structs and Swagger registration. Use Go templates for directory/settings pages and Vue only where a live manifest preview or repository picker needs interaction. The directory names above are proposed seams, not pre-existing packages.

## Complexity Tracking

No constitution violations require justification.
