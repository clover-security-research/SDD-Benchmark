# Implementation Plan: Releases and Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Build a workspace-scoped release workflow that assembles cross-project work items, supports release editing, approval and scheduling, and publishes stable notes to a branded changelog, feeds, subscriber email, integration notifications, and an embeddable widget. Implement persistence and authorization in Plane's Django API, keep workspace management in the React Router web app, and extend the public `apps/space` app for anonymous changelog and widget surfaces. Use the existing PostgreSQL, DRF, Celery, file storage, and integration patterns; isolate all public content through a single published-content projection that applies lifecycle, archive, changelog-enabled, and audience rules.

## Technical Context

**Language/Version**: Python 3.12, TypeScript, React (versions managed by the repository package catalog)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, PostgreSQL, React Router, MobX, existing Plane editor and file services; no new runtime dependency planned

**Storage**: PostgreSQL through `plane.db` models/migrations; existing object storage for copied images and logos; Redis/Celery for asynchronous delivery and due-release work

**Testing**: Existing API pytest unit/contract suites; web and public-app type checks and lint checks; manual end-to-end scenarios in `quickstart.md`. No browser-test runner is configured in the inspected web or space package manifests.

**Target Platform**: Plane Cloud and self-managed Plane installations; browser-based web app, public app, REST APIs, and Celery workers

**Project Type**: Full-stack monorepo feature: Django REST API plus authenticated web and public React Router applications

**Performance Goals**: Meet SC-003 and SC-004: at least 95% of scheduled releases visible within one minute; p95 public changelog request start under 200 ms and widget-entry request under 150 ms

**Constraints**: Pasted item input capped at 500 values; version at 40 characters; release note at 2,000 characters; feed at 50 releases; widget at 20 entries; confirmation expires in 48 hours; preview must be private; subscriber delivery at most once per release; image fetches must follow the URL security helper's SSRF-safe rules

**Scale/Scope**: Workspace-level settings, releases, audiences, reactions and subscribers. Initial public surfaces return the latest 50 releases or 20 widget entries; large lists are paginated and indexed. No tenant count or request-volume target is specified, so use existing Plane database and API scaling patterns.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit template placeholders and declares no ratified principles or gates. The applicable repository instructions require strict TypeScript, Django migrations generated with `makemigrations` plus `migrations_lockfile.txt`, use of existing UI primitives and `@plane/blocks` conventions, locale key synchronization, and feature tests during implementation.

| Gate | Result | Evidence / follow-up |
|---|---|---|
| Preserve existing architecture and language boundaries | PASS | Django domain/API and React Router apps already provide the required layers. This plan adds no new service or runtime dependency. |
| Workspace and project authorization | PASS | Release access is workspace-scoped. Release item operations use owner/editor authorization and do not grant project access; public serializers expose only published, audience-permitted snapshots. |
| Database and migration discipline | PASS | Add models/Issue fields in `plane.db`; generate migrations with the documented command and commit generated migration lockfile. |
| Public content, privacy, and delivery safety | PASS | Use a shared public projection, private responses for preview, expiring signed identity/confirmation tokens, unique delivery records, and SSRF-safe image fetches. |
| Existing UI and localization conventions | PASS | Add workspace UI in `apps/web`, public presentation in `apps/space`, use Propel primitives/blocks, and synchronize all locale keys from English. |
| Test and quality coverage | PASS | Implementation must add API unit/contract coverage and exercise workspace/public flows; use repository API and package checks. This planning step does not add or run tests. |

No constitution violations require complexity justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── releases-api.md
└── tasks.md                 # created by the separate tasks step
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/               # Release domain models and Issue release-note fields
├── db/migrations/           # generated migrations; migrations_lockfile.txt updated
├── app/permissions/         # release owner/editor/approver checks
├── app/serializers/         # authenticated release and settings serializers
├── app/views/               # release CRUD, workflow, settings and integration views
├── app/urls/                # workspace release/settings routes
├── space/                   # anonymous changelog, feed, subscriber and widget endpoints
├── bgtasks/                 # due publication, image copy and subscriber delivery tasks
└── tests/{unit,contract}/   # API permissions, lifecycle, privacy and integration coverage

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/  # release list and editor routes
├── app/(all)/[workspaceSlug]/(settings)/  # changelog settings routes
├── components/workspace/releases/         # release management UI
├── services/                              # release/settings API methods
└── store/workspace/                       # release client state

apps/space/
├── app/                                   # public changelog/release routes
├── components/changelog/                  # public page and widget rendering
├── services/                              # public changelog/widget API methods
└── store/changelog/                       # widget reader state

packages/i18n/src/locales/<lang>/          # synchronized release translation keys
```

**Structure Decision**: Use the existing Plane monorepo boundaries. Keep domain models in `plane.db`; put session-authenticated management endpoints in `plane.app`, API-key integration endpoints in `plane.api` (sharing the same release service and authorization rules), and anonymous/page/widget endpoints in `plane.space`. Build internal management in `apps/web` and public surfaces in the existing `apps/space` React Router app. No standalone release service or application is warranted.

## Complexity Tracking

No constitution violations.

## Phase 0: Outline & Research

See [research.md](./research.md) for repository research, resolved implementation choices, and alternatives considered. Key choices are to reuse Plane's centralized DB models and migrations, place release management in the existing API and web applications, extend `apps/space` for public rendering, and use idempotent Celery work for scheduled publication and email delivery.

## Phase 1: Design & Contracts

- [Data model](./data-model.md) defines workspace release configuration, editors, approvers, sections, item snapshots, audience targeting, subscribers, widget state, feedback, activity and delivery records.
- [API contract](./contracts/releases-api.md) defines the authenticated management/integration surfaces and anonymous changelog, feed, subscription and widget interfaces, including lifecycle and visibility rules.
- [Quickstart](./quickstart.md) records end-to-end validation scenarios and repository checks for implementation.

**Post-design Constitution Check**: PASS. The design maintains the existing app boundaries and dependencies, applies explicit workspace/object authorization, constrains anonymous responses through a single public-content policy, and records the migration, localization, and test work required by repository conventions. No new constitution rule or unresolved design clarification was found.
