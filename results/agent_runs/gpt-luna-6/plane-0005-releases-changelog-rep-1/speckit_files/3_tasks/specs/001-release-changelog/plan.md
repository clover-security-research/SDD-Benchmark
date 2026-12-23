# Implementation Plan: Releases & Public Changelog

**Branch**: `001-release-changelog` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-release-changelog/spec.md`

## Summary

Implement releases as workspace-level Django data and APIs, with explicit release roles layered over Plane workspace membership. Reuse Plane's issue activity and asset systems for cross-project release editing and image uploads. Build authenticated release management and settings in `apps/web`; render anonymous changelog pages and the embeddable widget in `apps/space`. Use PostgreSQL-backed publication snapshots and idempotent Celery jobs for scheduling, subscriber delivery, and release-published webhooks. Public serializers must exclude audience-targeted content; the widget applies audience checks for identified readers.

## Technical Context

**Language/Version**: Python 3.12; TypeScript/React using the repository's current React Router toolchain.

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, PostgreSQL, Redis, React Router, MobX, `@plane/editor`, and existing Plane asset, email, and webhook services.

**Storage**: PostgreSQL for release, audience, activity, subscriber, reaction, delivery, and snapshot records; existing Redis for queues/cache; existing S3-compatible storage for uploaded and copied public images.

**Testing**: API coverage follows `apps/api/plane/tests` (pytest, contract/API and unit suites); frontend checks and test conventions follow the owning app and package. The quickstart lists focused validation scenarios and repository commands; this planning step does not execute them.

**Target Platform**: Plane Cloud and self-managed deployments: Django API, Celery worker/beat, authenticated web app, public Space app, and an embedded widget.

**Project Type**: Full-stack monorepo feature spanning backend API/data, authenticated web UI, public web surfaces, and workspace integration events.

**Performance Goals**: Meet the spec's public changelog initial response p95 under 200 ms and eligible widget entries p95 under 150 ms. Support batches of 500 pasted work-item references, feeds of 50 releases, and widget responses of 20 eligible entries.

**Constraints**: Enforce workspace boundaries and release roles on every mutation; never disclose audience-targeted content through public page/feed/email or to an unmatched widget reader; scheduled content stays private until `publish_at`; publication, delivery, and webhook work must be retry-safe; release notes are capped at 2,000 characters and versions at 40; external image fetching must reuse Plane's URL security controls.

**Scale/Scope**: Workspace-level releases spanning projects, release editors/approvers, up to 500 references per paste operation, per-workspace audience configuration, confirmed subscribers, and a paginated public surface with a 50-release feed limit.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the generated template placeholders (`[PRINCIPLE_*]`, `[SECTION_*]`, and `[GOVERNANCE_RULES]`); it defines no ratified principles or gates. No substantive constitution compliance decision can be made from it. Against the repository guidance supplied for this work, the proposed architecture reuses Plane's existing Django/DRF, Celery, React Router, MobX, editor, storage, and i18n conventions. The separate API, authenticated web, and public Space surfaces are required by the feature's trust boundaries and user experiences. **Gate: no identifiable violation; constitution review is limited by the uninitialized template.**

## Project Structure

### Documentation (this feature)

```text
specs/001-release-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api-contract.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/                 # Release, section, item, audience, snapshot, subscriber, reaction, activity
├── db/migrations/             # Generated schema migrations and migration lockfile update
├── api/                       # Authenticated release/settings/integration endpoints and serializers
├── space/                     # Anonymous changelog/feed/widget endpoints and preview authorization
├── bgtasks/                   # Scheduled publish, image-copy, subscriber email, webhook jobs
└── tests/                     # API contracts, permissions, publication, audience, task idempotency

apps/web/
├── app/(all)/[workspaceSlug]/ # Release list/detail/editor routes and issue Release note integration
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/ # Changelog/widget settings
├── components/                # Release editor, item picker, review and scheduling controls
├── services/                   # Release/settings API clients
├── store/                      # Release workflow/settings state
└── components/issues/          # Release note entry in item detail and peek views

apps/space/
├── app/                        # Public changelog, release detail, feed and preview routes
├── components/                 # Branded public release and widget UI
└── services/                   # Public/widget API client

packages/types/                 # Shared API and release types
packages/constants/             # Release statuses, paths, and settings navigation values
packages/i18n/src/locales/       # English source strings mirrored across supported locales
```

**Structure Decision**: Extend Plane's existing monorepo. Use `apps/api/plane/db` and the current `plane.api`/`plane.space` API surfaces; put workspace-authenticated management in `apps/web`; put anonymous public pages and the iframe-hosted embeddable widget in `apps/space`. `apps/admin` remains instance administration and is not the workspace settings surface.

## Constitution Check (Post-Design)

The design continues to reuse existing services and does not add a new deployable service or external dependency. Data isolation, role checks, and public/private serialization are explicit in the contracts and data model. No further conflict with the available repository guidance was identified. The constitution limitation remains: the repository constitution is still a template with no operative principles.

## Complexity Tracking

No constitution violations requiring an exception were identified. The multiple API and frontend surfaces follow the feature's authenticated-management, public-reader, and embedded-widget requirements.
