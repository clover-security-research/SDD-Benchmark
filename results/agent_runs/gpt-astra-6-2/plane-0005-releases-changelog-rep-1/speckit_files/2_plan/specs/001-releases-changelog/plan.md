# Implementation Plan: Releases & Public Changelog

**Feature** `001-releases-changelog` · **Date** 2026-12-24 · **Input** [Approved feature specification](spec.md). Git checkout is detached.

## Summary

Deliver a workspace release editor that assembles work across projects, a reviewed publication workflow, and a Space-hosted changelog with RSS, subscriber email and a targeted embed. The editable note belongs to the work item. Publication captures an edition in PostgreSQL. Every customer surface reads that edition through the same eligibility rules.

## Technical Context

| Area | Implementation target |
|---|---|
| Language and frameworks | Python 3.12, Django 5.2, DRF, Celery 5.5. Strict TypeScript, React Router, React, MobX and the existing Plane editor. Use workspace packages and catalog pins. |
| Persistence and delivery | PostgreSQL constraints and transactions, Redis/Valkey for reusable projections, existing Celery broker and Beat, private S3-compatible storage, instance mail transport and workspace webhooks. |
| Deployment | Plane Cloud and self-managed Linux stack, Web, Admin, Space SSR and browser embed. Preserve configured Space base path and support canonical public routes through both deployment proxies. |
| Tests | Django pytest unit, contract and integration coverage with PostgreSQL and MinIO. Use the editor's Vitest suite for rich-text helpers. Validate browser workflows, HTTP cache behavior and edge timings in a production-like deployment. |
| Limits | 500 paste inputs, 2,000 visible note characters, 40-character version, latest 20 eligible widget entries and 50 eligible RSS releases. Default image budget 10 MB, 30 seconds total and five redirects per image. |
| Acceptance targets | Five-project, 46-item assembly under five minutes. Publication and email dispatch in the selected minute. Edge p95 below 200 ms for changelog TTFB and 150 ms for widget entries, with at least 95% widget content cache hits. |

## Constitution Check

Pre-research gate passed. The checked-in constitution is an unratified template with no operative principles. The supplied repository guide governs this plan. Post-design gate passed against that guide: use existing apps and services, feature unit tests, pnpm checks, generated Django migration and lockfile, synchronized UI locales, and copyright headers on new Python and TypeScript sources. Use the translation workflow when implementing locale changes. No constitutional exception is required.

## Project Structure

### Documentation (this feature)

[Research](research.md) records the design choices. The [data model](data-model.md), [workspace API](contracts/workspace.md), [delivery interfaces](contracts/delivery.md) and [validation guide](quickstart.md) define the Phase 1 outputs.

### Source code (repository root)

| Area | Location and responsibility |
|---|---|
| Domain | `apps/api/plane/db/models/` and `db/migrations/` for workspace-owned records. Put shared release commands/selectors in a release domain module under `apps/api/plane/`. |
| Adapters | `apps/api/plane/app/` for editor and settings, `api/` for v1 automation, `space/` for customer surfaces, `license/` for instance configuration. Scope the feature separately from instance product-update records. |
| Delivery | `apps/api/plane/bgtasks/`, `celery.py`, `utils/url_security.py` and existing email templates, webhook and asset integrations. |
| Internal UI | `apps/web/app/routes.ts`, `components/workspace/sidebar/`, issue detail and peek components, release editor/settings and `store/`. Use Propel primitives, composite blocks, shared service clients and release DTOs in `packages/services` and `packages/types`. |
| Public and operator UI | `apps/space/app/routes.ts`, Space components and static embed loader, `apps/admin/app/` Features screen. Extend CE and all-in-one proxy routing before the Web fallback. Text keys in `packages/i18n/src/locales/`. |
| Verification | `apps/api/plane/tests/`, editor package tests and the deployed acceptance scenarios in the quickstart. |

## Delivery sequence

1. **Assemble (FR-001–007).** Add additive schema and empty notes for existing issues. Build scoped commands before the v1 and session adapters. Add list filters and numeric sorting, invitation acceptance, transfer, cross-project paste diagnostics, rich note below description in detail and peek, and ordered section editing. Apply the workspace label map only when inserting an item.
2. **Review and snapshot (FR-008–013, FR-023).** Ship private image staging, transitions and attributed activity before exposing publish controls. Create one publication command for immediate, ETA and recovery jobs. Validate edition consistency, role changes and simultaneous attempts against real PostgreSQL.
3. **Expose Space (FR-014–017).** Implement eligibility and media delivery first. Add branded page, detail, RSS, private preview and public-only mail using the same projection. Add narrow root routing for the changelog, including feed and detail. Verify archive, alias resolution and cache invalidation end to end.
4. **Embed and engage (FR-018–022).** Deliver admin settings, key rotation, backend identity examples, widget badge and panel, browser-local anonymous state, account-independent reader state and Intake feedback. Respect host preferred color scheme. Verify isolation with interleaved requests before enabling shared projection caching.
5. **Measure and roll out (FR-024–025).** Record publication counts by workspace and month, active-workspace denominator, paste attempts/results, handwritten entry fraction and creation-to-publication duration. Count page views, feed fetches, widget opens, observable email opens, reactions and created feedback. Measure edge response percentiles and cache hits/misses before private overlays. Use bounded metric labels and exclude subscriber addresses, tokens, source URLs and content. Gate internal API, workers and navigation on instance availability. Gate customer responses, assets and dispatch on workspace public enablement. Enable Cloud beta cohort on 2027-03-08, general availability on 2027-04-19 and self-managed default on in 1.15 with an instance-admin switch. Apply migrations before enabling writers. On rollback disable access and pause pending dispatch, retaining durable editions, schedules and consent for reconciliation.

## Complexity Tracking

No gate violations.
