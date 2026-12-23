# Implementation Plan: Git Sync

**Branch**: `001-git-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Build Git Sync as a provider-neutral integration in the existing Django/DRF API and Next.js web app. Keep workspace and personal provider credentials in protected connection records; represent provider repositories independently from project links so one repository can serve several projects; persist provider activity and idempotent inbound deliveries; and process webhooks asynchronously through Celery. Add GitHub.com, GitHub Enterprise Server, and GitLab adapters over the existing `requests` dependency, with per-connection TLS and controlled outbound networking for self-managed hosts. Surface the feature in workspace/project settings, the work-item Development panel and actions, sync diagnostics, and Plane's supported API v1.

The existing GitHub importer/sync schema is retained as a migration source, not extended as the new domain: its repository-to-sync one-to-one relation and project-scoped sync shape do not support cross-project links or multiple providers. A migration preserves links and available history, while new inbound traffic and writes use the Git Sync domain.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`), TypeScript/React (Next.js web app)

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3, PostgreSQL, Redis, `requests` 2.33.0, `cryptography` 50.0.0; existing workspace package dependencies for the web app. No new provider SDK is required for the planned REST calls.

**Storage**: PostgreSQL through Django models; Redis/Celery for asynchronous delivery processing and retry. Store provider payloads and diagnostic excerpts with explicit retention and redaction rules.

**Testing**: API unit and contract tests using the existing pytest/pytest-django setup; web validation through existing package checks and focused UI flows. This plan does not run tests.

**Target Platform**: Plane Cloud and self-managed Plane deployments; provider endpoints are GitHub.com, GitHub Enterprise Server, GitLab.com, and self-managed GitLab.

**Project Type**: Existing full-stack web application with Django REST API and Next.js apps.

**Performance Goals**: Under normal provider availability, median accepted-event-to-Development-panel time under 5 seconds and 95% within 30 seconds. Keep provider calls out of the synchronous webhook request path and cap diagnostic response excerpts at 2 KB.

**Constraints**: Provider API rate limits and availability; asynchronous processing and idempotent retry; no persisted credential may be returned after save; work-item visibility must match existing issue permissions; keep sync-log entries visible for the previous 30 days; preserve unlinked history and clean orphaned commit records after 90 days; allow admin-configured private provider hosts while preventing requests to loopback, link-local, metadata, and other prohibited destinations; supplied certificate bundles must be used without disabling certificate verification.

**Scale/Scope**: Three provider families, workspace and personal connections, repositories linked to multiple projects, asynchronous webhook processing, and migration of the 214 identified legacy workspaces. Support branch, pull/merge request, commit, work-item reference, automation mapping, provider-side summary, sync log, replay, and outbound branch/draft request workflows.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and no ratified principles, constraints, or governance rules. There are therefore no constitution gates to evaluate. Proceed using the repository instructions and existing conventions as the applicable constraints.

| Gate | Status | Basis |
|---|---|---|
| Constitution principles | PASS (no principles defined) | Constitution file contains placeholders only. |
| Existing architecture and dependencies | PASS | Use Django/DRF, Celery, PostgreSQL, Redis, requests, and existing web packages. |
| Permission and credential boundaries | PASS with design controls | Reuse issue authorization and secret-hiding patterns; detail in research and contracts. |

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
└── spec.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/integration/
│   └── git_sync.py                 # Connections, repositories, links, activity, delivery/log records
├── app/
│   ├── serializers/git_sync.py
│   ├── views/git_sync/             # Settings, repository links, activity, diagnostics, callbacks
│   └── urls/git_sync.py
├── api/
│   ├── serializers/work_item.py    # Additive development representation
│   ├── views/work_item.py          # Development read and repository-link management
│   └── urls/work_item.py
├── services/git_sync/              # Provider adapters, reference parsing, event/application services
└── bgtasks/git_sync_task.py        # Durable asynchronous event processing and replay

apps/web/
├── services/integrations/git-sync.service.ts
├── components/integration/git-sync/ # Connection, repository, mapping, and sync-log UI
├── components/issues/issue-detail-widgets/ # Development panel and create-branch/PR actions
└── store/                          # Feature state only where existing issue/settings stores require it
```

**Structure Decision**: Extend the existing full-stack application rather than introducing a new app or provider-specific service. Keep domain logic and provider-specific HTTP handling in a cohesive backend service package; expose workspace UI endpoints through `plane.app` and programmatic work-item/repository-link endpoints through `plane.api` to match the two existing API surfaces. Add app settings UI alongside workspace integrations and project integration components, and add the Development panel through the existing work-item detail widget composition.

## Design Outline

1. Add Git Sync settings, connection and repository-access records, project repository links, normalized activity/reference records, inbound delivery records, and outbound call logs. Apply database uniqueness constraints for provider identity and event idempotency.
2. Implement provider adapters behind a common interface for identity/version checks, repository listing, webhook verification, branch creation, draft pull/merge request creation, and summary-comment create/update. Use provider-specific authentication and base API address rules.
3. Authenticate webhook deliveries at ingress, persist a delivery record with a unique provider delivery key, enqueue processing, and return promptly. Process delivery records idempotently, update activity and references, apply eligible state automation, and update the single provider-side summary when enabled.
4. Authorize Development reads through the same work-item queryset and permissions as the existing issue detail; authorize repository-link writes at project-admin scope. Apply the same access rules in API v1.
5. Migrate legacy GitHub connections, repository links, and recorded activity into Git Sync while preserving identifiers/history where possible. Keep a compatibility path for reading migrated links and show the replacement notice on legacy settings.
6. Add connection-test diagnostics, 30-day scoped sync logs, replay, settings defaults, per-workspace feature enablement, and retention cleanup as explicit operational surfaces.

## Constitution Check (Post-Design)

No constitution principles are defined in the checked-in template, so no new gate is introduced by this design. The design remains within existing repository architecture and makes the principal security and authorization controls explicit: per-connection credentials never appear in serializers, webhook verification precedes persistence, self-managed outbound hosts are constrained and pinned, provider work is asynchronous and idempotent, and all Development/API v1 reads follow issue visibility permissions.

## Complexity Tracking

No constitution violations are identified. The provider adapter layer and new normalized model set are required by the three provider families, personal/workspace connection scopes, cross-project repository links, and replayable event history in the specification; extending the legacy GitHub-only schema would not satisfy those requirements safely.
