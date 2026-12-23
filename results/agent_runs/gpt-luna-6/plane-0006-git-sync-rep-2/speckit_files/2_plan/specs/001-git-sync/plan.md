# Implementation Plan: Git Sync

**Branch**: `001-git-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Add provider-neutral GitHub and GitLab connections, multi-project repository links, webhook-driven development records, work-item reference resolution, optional state automation and pull/merge request comments. Implement the domain in the existing Django API and Celery worker, expose authenticated REST resources, and add typed React Router UI and shared TypeScript contracts. Preserve the legacy GitHub repository/project links through an idempotent first-open migration. Detailed decisions are recorded in [research.md](research.md), the model contract in [data-model.md](data-model.md), HTTP contracts in [contracts/](contracts/), and end-to-end validation scenarios in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python 3.12; TypeScript/React 19 (repository versions)

**Primary Dependencies**: Django 5.2, Django REST Framework, Celery 5.5, PostgreSQL, Redis; React Router, MobX/SWR, `@plane/types`; existing `requests`, `cryptography`, and PyJWT dependencies. No new provider SDK is planned for v1.

**Storage**: PostgreSQL via Django models; Redis/Celery for asynchronous webhook processing; provider credentials encrypted at rest using the existing encryption utility and never serialized back to clients.

**Testing**: API pytest unit and contract suites under `apps/api/plane/tests`; frontend package lint/type checks and existing component/service test conventions. New migrations must be generated with `makemigrations` and update `apps/api/migrations_lockfile.txt`.

**Target Platform**: Plane Cloud and self-managed deployments; API/worker containers on Linux, browsers supported by `apps/web`.

**Project Type**: Existing web application with Django API and React frontend.

**Performance Goals**: At least 95% of valid provider deliveries reflected on the work item within 30 seconds; webhook receipt must enqueue work without waiting on provider API calls. Keep work-item development reads bounded to branches, PRs/MRs and the latest 20 commits.

**Constraints**: Enforce existing workspace/project/item authorization; verify provider webhook signatures; deduplicate deliveries and state transitions; redact credentials, webhook secrets and credential-bearing headers; cap diagnostic response excerpts at 2 KB; retain sync logs for 30 days; support operator-approved self-managed hosts and CA bundles without changing Plane host configuration.

**Scale/Scope**: GitHub.com, GitHub Enterprise Server, GitLab.com and self-managed GitLab; multiple connections per workspace and multiple project links per repository; one development activity item may reference multiple workspace work items.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and defines no ratified principles or gates. The repository `AGENTS.md` rules provide the applicable constraints: strict TypeScript, Django/uv dependency and migration conventions, copyright headers for new source files, and tests for features.

**Gate (before research)**: PASS. No constitution rule is defined that blocks the design. The implementation plan stays within the existing API, worker, frontend and shared-types projects and does not require a new dependency.

**Gate (after design)**: PASS. Persistence, API authorization, async work, logging, frontend types, migrations and validation all map to existing project patterns. Credential encryption and provider-host validation are explicit design requirements. No unjustified project or dependency expansion is proposed.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    └── provider-webhooks.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/integration/       # Provider connection, repository link, activity and delivery models
├── app/views/integration/       # Authenticated connection, repository, activity and diagnostics APIs
├── app/serializers/             # Redacted request/response serializers
├── app/urls/                    # Authenticated Git Sync routes
├── bgtasks/                     # Webhook processing, replay, comment sync and log cleanup
├── utils/integrations/git_sync/ # Provider adapters, signatures, references and orchestration
└── tests/{unit,contract}/       # Model, adapter, permission, idempotency and API coverage

apps/web/
├── app/                          # Workspace integration and project settings routes
├── components/integration/       # Connection, repository link and sync diagnostics UI
├── components/issues/            # Work-item Development panel
├── services/integrations/       # Typed Git Sync API service methods
└── store/                        # UI state where existing feature patterns require it

packages/types/src/integration/  # Shared provider connection and Git Sync response types
```

**Structure Decision**: Extend the existing Django monolith and `apps/web` React Router application. Keep provider logic behind a small backend adapter boundary, use Celery for delivery work, and keep shared client payload types in `@plane/types`. The paths above are intended locations; implementation should follow current URL and module conventions found beside the existing integration and issue code.

## Complexity Tracking

No constitution gate is violated. No additional project, service, or provider SDK is introduced.
