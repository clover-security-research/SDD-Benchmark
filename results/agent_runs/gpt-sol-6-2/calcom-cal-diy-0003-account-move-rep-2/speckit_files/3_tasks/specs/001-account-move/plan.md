# Implementation Plan — Account Move

**Spec Kit branch** — `001-account-move` (detached checkout at `ae027bb70e`)  
**Date** — 2026-12-09  
**Input** — [Account Move specification](spec.md)

## Summary

Build web-only account export and import with a shared preview, background apply and report flow. Use versioned snapshots, source-scoped identity mappings and side-effect-free booking writes to preserve existing attendee links and support repeat imports. Add sign-up, admin batch onboarding and Cal.com retrieval on top of the same import service.

## Technical Context

- **Language and dependencies** — TypeScript 5.9.3, Next.js 16 App Router, React, tRPC, Zod, Prisma, PostgreSQL and Yarn/Turbo. Use Node streaming for archive I/O and the existing database-backed tasker.
- **Storage** — PostgreSQL for runs, claims, mappings and reports. Private shared durable volume for streamed artifacts, with existing application media handling for durable imported images.
- **Testing** — Vitest unit and database integration coverage, Playwright for web and attendee entry points, Biome and `yarn type-check:ci --force`.
- **Platform and scope** — Self-hosted web deployments, four import entry points, 31-account batches, configurable 200 MB default, 24 months of hosted booking history.
- **Performance** — Measure submission to readiness and completion, including queue time. Aim for a majority of benchmark exports ready within one minute and complete representative self-service moves within ten minutes. Use bounded streaming and capped worker concurrency.

## Constitution Check

**Pre-research** — Pass. The constitution file is an unratified template. Apply the project development guide. Plan layered changes, explicit Prisma selects, type-safe validation, page and server authorization, direct imports and translated UI.

**Post-design** — Pass. Services own portability and matching policy. Repositories own persistence. Booking imports bypass interactive mutation side effects. Stage reviewable changes by persistence, core workflow, web entry points and adapter. The implementation phase requires repository approvals for schema changes, cross-package changes, any direct ZIP dependency and full E2E execution. This planning step changes documentation only.

## Project Structure

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/account-move.md

apps/web/app/(use-page-wrapper)/settings/
apps/web/app/(use-page-wrapper)/signup/
apps/web/app/api/auth/signup/
apps/web/app/api/tasks/
apps/web/modules/settings/
apps/web/playwright/
packages/features/account-move/           # proposed schemas, services and persistence
packages/features/tasker/
packages/features/flags/
packages/trpc/server/routers/
packages/prisma/schema.prisma
packages/prisma/migrations/
packages/i18n/locales/en/common.json
```

Add account-move server logic to the existing features package. Use App Router handlers for byte streams and web tRPC for structured control operations. Integrate with existing signup gates, password reset, settings navigation and cron. Use `ErrorWithCode` in services and translate errors at API boundaries.

## Phase 0 — Research

[Research decisions](research.md) resolve job execution, archive storage, transfer trust, reconciliation, external adapter and rollout choices.

## Phase 1 — Design

1. Define v1 schemas and explicit projections. Export one hosted account's records with snapshot-consistent ownership, stable IDs, absolute image URLs and protected connection envelopes. Invalidate prior generations at request time, publish atomically, and sweep expired exports and retry artifacts.
2. Stage upload, link and Cal.com inputs into the same validated preview. Bind confirmation to input digest, actor, target and reviewed policy. Recheck authorization and conflicts at confirmation and execution. Generate a fresh preview if reviewed mutations materially change.
3. Claim or create the target account once per authorized attempt. Apply profile, schedules, event types, apps, bookings, images and webhooks in dependency order. Commit bounded transactions and durable checkpoints. Continue independent work on failures and report blocked dependent records. Use database uniqueness and fenced writes for retries and overlap.
4. Preserve booking UIDs and supported reschedule/recurrence relationships. Reconcile children and references in place. Verify original page, reschedule and cancel routes using same-domain fixtures. Preserve existing destination identity and disable every imported webhook subscription.
5. Add settings, signup, admin batch and audit reports. Roll out behind `account-move` as opt-in on 2027-02-22 and change the default in v6.5 on 2027-04-05. Instrument exports, downloads, imports by entry point, queue and step timings, rerun share, 14-day app reconnects and 30-day attributable booking-not-found visits using privacy-safe operation counters.

See the [data model](data-model.md), [web and archive contracts](contracts/account-move.md) and [validation guide](quickstart.md).
