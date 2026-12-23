# Implementation Plan: Git Sync

**Branch**: `001-git-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Build a provider-neutral Git Sync capability for GitHub and GitLab in the existing Django API and Next.js/TypeScript web application. Add protected workspace and personal connections, multi-project repository links, normalized development activity and work-item references, state automation, pull/merge request summaries, work-item actions, diagnostics, and a 30-day sync log. Receive provider webhooks through verified, idempotent ingress and process accepted deliveries asynchronously with Celery. Migrate legacy GitHub repository and synchronization data additively, retaining source records until reconciliation is complete.

## Technical Context

**Language/Version**: Python 3.12 (Django API; see `apps/api/pyproject.toml`), TypeScript/React (web app; workspace-pinned Node and package versions)

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3, Redis, PostgreSQL; Next.js/React, MobX and existing `APIService` clients. Use first-party provider REST APIs through a normalized provider-adapter boundary.

**Storage**: PostgreSQL models in `apps/api/plane/db/models/`; protected credentials encrypted at rest through a dedicated credential service backed by the deployment secret key; Redis/Celery for asynchronous delivery processing.

**Testing**: Django pytest unit, contract, and integration tests under `apps/api/plane/tests/`; existing web package test framework and type/lint checks. Test strategy is recorded in the plan; tests are not run as part of this planning step.

**Target Platform**: Plane Cloud and self-managed deployments supported by the existing API, worker, database, and web app.

**Project Type**: Multi-app web service (Django REST API + TypeScript web app + shared packages).

**Performance Goals**: Meet SC-002: at least 95% of valid deliveries reflected on relevant items within 30 seconds and median below 5 seconds. Webhook acknowledgement should only verify, persist/deduplicate, and enqueue; provider calls and state processing run asynchronously.

**Constraints**: Preserve input host information while validating it for safe outbound requests; require TLS by default and validate configured certificate bundles; prevent unsafe redirects and credential leakage. Keep payloads out of error-reporting breadcrumbs. Enforce workspace/project/owner permission checks server-side. Preserve history after unlink. Keep legacy data until migration verification. Respect the spec's 30-day sync-log and 90-day unlinked-activity retention windows.

**Scale/Scope**: GitHub.com, GitHub Enterprise Server, GitLab.com, and self-managed GitLab; multiple repositories per project, repositories shared across projects, and references to any matching work item in the workspace. Cloud beta and GA/self-managed rollout follow FR-021.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders, so it defines no usable principles or gates. No constitution-specific violation can be evaluated. Repository-level constraints are incorporated: follow Django/TypeScript conventions, generate migrations with Django and update `apps/api/migrations_lockfile.txt`, and use the existing package/component boundaries. The proposed work spans the existing API, web app, and shared types; it does not add another deployable project or introduce a new framework.

**Gate (pre-research)**: PASS with the limitation above; no enforceable constitution rules are present. Security-sensitive credential handling, webhook verification, and authorization remain required design gates from the feature specification.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── git-sync-api.md
├── checklists/
│   └── requirements.md
└── spec.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/integration/       # Provider-neutral connection, repository, activity, reference, delivery, log models
├── db/migrations/               # Generated schema and additive legacy-data migration
├── app/views/integration/       # Authenticated connection, repository-link, development and log endpoints
├── app/urls/                    # Git Sync API route registration
├── bgtasks/                     # Delivery processing, summary refresh and retention cleanup
├── integrations/git_sync/       # Provider adapters, OAuth connection helpers, webhook verification and mappers
└── tests/{unit,contract}/       # Adapter, authorization, API, event idempotency and migration coverage

apps/web/
├── services/git-sync.service.ts # Typed Git Sync API client
├── store/git-sync/              # Connection, repository-link, activity and log state where shared state is needed
├── components/git-sync/         # Shared connection, repository picker, development and diagnostics UI
└── app/                         # Workspace settings, project settings, profile connections and work-item panels

packages/types/src/git-sync/     # Shared API types
packages/constants/src/          # Git Sync route/config constants where appropriate
packages/i18n/src/locales/       # User-facing strings in all supported locales
```

**Structure Decision**: Extend the current Django API and web app. Keep provider-specific HTTP, authentication, and payload normalization behind a backend adapter package under `apps/api/plane/integrations/git_sync/`; expose stable REST contracts to the web client. Use `BaseModel` for workspace-level objects and project-scoped models where `ProjectBaseModel` fits. Place workspace settings beside existing integrations, project repository/state settings beside project settings, personal connections in profile settings, and Development as a separate work-item detail panel. Exact module names can follow existing local naming once implementation starts.

## Constitution Check (post-design)

The same constitution limitation applies: the file remains a placeholder. The design uses existing frameworks, database, queue, API, and UI conventions; secrets are never serialized, webhook deliveries are authenticated and deduplicated, and authorization is enforced by the API. No constitution violation is identified. Migration is additive and legacy source records remain available until data reconciliation passes.

**Gate (post-design)**: PASS subject to implementation validating the existing legacy synchronization data and provider capability differences before final migration/cutover. No `NEEDS CLARIFICATION` remains; the decisions and assumptions are recorded in [research.md](research.md).

## Complexity Tracking

No constitution violations require justification. The new provider-neutral model set and adapter boundary are necessary for multi-provider hosts, personal/workspace owners, shared repository links, and durable event history in FR-001–FR-022; extending the old project-scoped GitHub-only tables cannot represent those requirements safely.
