# Implementation Plan — Releases & Public Changelog

**Feature branch** — `001-releases-changelog` (Spec Kit feature name, checkout detached at `18bdefae3`)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Add workspace Releases to Plane Web for cross-project assembly, note editing, review, and publication. Django owns permissions and release transitions. Celery prepares and publishes immutable snapshots and dispatches durable delivery records. Space hosts the changelog and RSS, and serves an embedded widget backed by the same audience projection.

## Technical Context

| Area | Choice |
| --- | --- |
| Language | Python 3.12, strict TypeScript, Node ≥22.22, pnpm 11.10 |
| Dependencies | Django 5.2, DRF, Celery and django-celery-beat, React Router, React, MobX, Plane editor and Propel |
| Storage | PostgreSQL for authoritative state, Redis for task/cache infrastructure, Plane object storage for images |
| Tests | Django/pytest Docker unit, contract and worker integration tests, frontend component tests via existing Vitest conventions where shared packages own components, browser validation for Web and Space |
| Target | Cloud and self-managed Plane, modern browsers and cross-origin embedded iframe |
| Targets | Public page p95 TTFB below 200 ms, widget p95 below 150 ms, ≥95% eligible public widget cache hits, due release visible during its scheduled minute under normal operation |
| Scope | One changelog per workspace, 500 references per addition, 20 eligible widget entries, 50 eligible feed releases, single-language release content |

## Constitution Check

Pre-design and post-design gates pass. The constitution is an unratified template without project-specific gates. Apply the repository guide for app placement, package imports, unit tests, translation parity, copyright headers, pinned uv and generated migration lockfile. Design uses existing deployable applications and services. No complexity exception is required.

## Project Structure

| Existing path | Planned integration |
| --- | --- |
| `apps/api/plane/db/models`, `apps/api/plane/db/migrations` | Release, settings, snapshot, subscriber and widget records plus additive Issue fields |
| `apps/api/plane/app`, `apps/api/plane/api`, `apps/api/plane/space` | Session authoring, actor-scoped CI API, reader endpoints |
| `apps/api/plane/bgtasks`, `apps/api/plane/celery.py` | Image preparation, due publication, outbox recovery |
| `apps/api/plane/tests` | Permission, transition, asset, delivery and isolation coverage |
| `apps/web/app`, `apps/web/components`, `apps/web/store` | Workspace routes and sidebar, release workspace, work-item detail and peek, settings and MobX |
| `apps/space/app`, `apps/space/components` | Explicit changelog and RSS routes, widget iframe, preview |
| `apps/admin/app`, `apps/api/plane/utils/instance_config_variables` | Instance toggle, authorized intranet sources and operational overrides |
| `packages/editor`, `packages/types`, `packages/services`, `packages/i18n` | Rich text, typed contracts, service clients and localized UI strings |

## Design and implementation sequence

1. Establish workspace-scoped storage, role policy and feature gates. Use additive nullable note fields so existing items start empty. Generate migrations and the lockfile with the repository command. Use the instance configuration pattern for self-managed 1.15 default-on behavior, with God mode override. Cloud workspace entitlement controls beta from 2027-03-08 and GA from 2027-04-19. Apply release and changelog gates independently server-side.
2. Build authoring and CI assembly on a common service (FR-001–012, FR-029–030). Filter picker membership explicitly. Keep paste workspace-wide and return its results through a dedicated release-row serializer. Reuse issue activity for note edits with the real actor. Add workspace settings and editor image handling.
3. Add review, scheduling and snapshot publication (FR-013–018). Prepare assets ahead of scheduled publication and refresh preparation on edits. Commit the snapshot, activity and outbox together under a release lock after rechecking eligibility and source revision. Support correction and archival with stable reader identity and immediate visibility changes.
4. Deliver Space listing/detail, feed, subscriptions and widget (FR-019–028, FR-034). Use one server-side visibility projector and representation-specific cache policy. Connect verified feedback to Intake and route release events through the workspace webhook mechanism.
5. Instrument FR-033 with aggregate adoption and release metrics, note coverage, paste results, draft duration, reader and delivery events, reaction/feedback counts, latency and cache outcome. Track email opens with an opaque delivery identifier and count tracked requests as an estimate. Omit note content, source URLs, tokens and reader PII from telemetry. Validate staged rollout with [quickstart.md](quickstart.md), including latency measurements and representative usability studies.

## Design artifacts

- [Research and decisions](research.md)
- [Data model and state transitions](data-model.md)
- [API and reader contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
