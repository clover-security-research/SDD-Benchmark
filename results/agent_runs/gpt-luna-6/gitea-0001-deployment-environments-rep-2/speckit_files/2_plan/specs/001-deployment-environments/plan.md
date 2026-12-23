# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add repository-scoped Actions environments, environment secrets and variables, and conjunctive deployment protection gates. Extend the Actions job parser and persisted job model to capture the environment name, then create a durable deployment attempt when the job becomes eligible for runner dispatch. Evaluate the feature flag, environment existence, ref policy, reviewer quorum, wait timer, current Actions authorization, and fork restrictions before creating a runner task or resolving environment values. Reuse Gitea’s Actions models, encrypted secret service, audit event UI, Swagger REST API, and server-rendered repository settings pages. Keep the feature disabled by default.

## Technical Context

**Language/Version**: Go 1.27; TypeScript for interactive frontend code

**Primary Dependencies**: Gitea chi web routing, XORM, Actions workflow parser and runner protocol, Vue 3 where interactive behavior requires it, existing secret encryption and audit services; no new external dependency planned

**Storage**: Gitea-supported SQLite, MySQL, PostgreSQL, and MSSQL databases; new Actions environment, protection, deployment attempt, review, and audit-integrity state rows

**Testing**: Go unit and integration tests, model migration tests, template and frontend checks, and focused Playwright e2e coverage following docs/testing.md

**Target Platform**: Self-hosted Gitea web service and Actions runners on supported server platforms

**Project Type**: Go web application with REST APIs, Go templates, and Vue/TypeScript frontend modules

**Performance Goals**: The specification sets no numeric latency target. Keep environment and policy reads indexed by repository and environment, and avoid slowing runner polling for jobs without an environment target.

**Constraints**: Feature flag defaults off; a target must resolve to a configured repository environment; no environment values or runner task are released until all gates pass; preserve existing Actions permission and fork protections; support all configured database backends; keep web and REST authorization consistent; only repository-scoped environments are in this release.

**Scale/Scope**: Any Actions workflow in one repository may target any environment in that repository. Persist one deployment attempt for each environment-targeting job attempt. Organization-shared environments, external change-management callbacks, break-glass release, deployment OIDC subject claims, and progressive rollout helpers are out of scope.

## Constitution Check

The supplied constitution file contains only the Spec Kit placeholder text (including placeholder principle names and descriptions); it defines no ratified principles or project-specific gates. No constitutional requirements can therefore be evaluated or reported as violations. The design follows the repository’s documented backend, frontend, testing, migration, and API conventions.

**Pre-research gate**: Pass. No enforceable constitution gate is stated.

**Post-design gate**: Pass. The design adds no new runtime dependency or project boundary. API, UI, persistence, audit, and runner changes remain within the existing Gitea application layers.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── environments-api.md
└── tasks.md              # Created only by the separate tasks step
```

### Source Code (repository root)

```text
models/actions/                 # Environment, policy, deployment-attempt, review, and job status persistence
models/audit/                   # Environment audit action metadata and integrity fields
models/secret/                  # Environment secret encryption and job-scoped resolution
modelmigration/v29/v370.go      # New schema migration; v369 is current in this checkout
modules/actions/jobparser/      # Parse the supported job environment declaration
modules/setting/actions.go      # Disabled-by-default environment feature setting
custom/conf/app.example.ini    # Example configuration option
modules/structs/                # REST request and response types
services/actions/               # Gate evaluation, environment values, reviews, retries, notifications
services/audit/                 # Environment audit recording and integrity verification
services/cron/tasks_actions.go  # Re-evaluate expired deployment wait periods
routers/api/v1/repo/            # Environment and pending-deployment REST handlers
routers/api/v1/swagger/         # API schemas and generated Swagger
routers/web/repo/setting/       # Repository environment configuration handlers
routers/web/repo/actions/       # Pending deployment and review pages
routers/web/web.go              # Web route registration
templates/repo/settings/        # Environment management pages
templates/repo/actions/         # Pending deployment and review UI
options/locale/locale_en-US.json
web_src/js/features/            # Only for interactions that need client-side behavior
tests/integration/              # Persistence and end-to-end workflow integration coverage
tests/e2e/                      # Focused reviewer and settings browser coverage
```

**Structure Decision**: Extend existing Actions, audit, settings, API, and repository page packages. Keep business rules in services/actions and persistence in models/actions. Add a new migration in the current v29 migration series. Render straightforward settings and review pages with Go templates; use the existing frontend framework only where batch-review interactions need client-side requests.

## Complexity Tracking

No constitution violation or additional project boundary requires justification.
