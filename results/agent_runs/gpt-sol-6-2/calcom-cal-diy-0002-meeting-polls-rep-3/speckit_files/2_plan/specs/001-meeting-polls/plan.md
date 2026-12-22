# Implementation Plan: Meeting Polls

**Branch** `001-meeting-polls` (Spec Kit label, detached Git HEAD) | **Date** 2026-12-08 | **Spec** [Meeting Polls](spec.md)

## Summary

Add group voting and capacity-limited sign-up sheets to Bookings and event types. Reuse the current booking lifecycle for owner appointments, and isolate participant identity and calendar information through server-side authorization and projections. Persist poll state and booking linkage atomically and deliver calendar, email and integration effects through durable work.

## Technical context

| Area | Choice |
|---|---|
| Language and runtime | TypeScript 5.9.3 on the repository Node/Yarn runtime. Yarn 4.12.0 and Turbo. |
| Web and API | Next.js 16.4.3 App Router, React, Tailwind, NextAuth, tRPC/Zod and next-i18next. |
| Storage and services | PostgreSQL through Prisma 6.16.1, existing booking, calendar, conferencing, email, embed, flags and tasker. Parse subscriptions with existing node-ical. |
| Validation | Vitest, PostgreSQL integration tests, Playwright, provider integration fixtures and timed usability/load exercises. |
| Bounds | 3–10 options, 50 open polls per owner and 500 participants per poll by default, 1–50 places and 1–10 claims, 180-day credentials, 10-second/5 MB calendar checks. |
| Performance | SC-003 p95 below 300 ms for 400 verified claim attempts over two minutes, with no overbooking. Measure synchronous accepted booking persistence and monitor provider delivery separately. |

## Constitution check

The constitution is an unfilled template. Apply the repository's active AGENTS.md engineering rules. The initial design uses existing dependencies and modules, typed interfaces, explicit Prisma selects, page-level permission checks backed by service authorization, direct imports, translation keys and thin routers with service-owned business logic. The required schema and cross-package changes are described at design level. Implementation review should split changes into focused dependency-ordered slices and observe repository approval boundaries. No code-level gate applies to the planning-only changes.

Post-design review passes. The artifacts specify bounded and transactional writes, migration defaults, scoped viewer projections, targeted validation and compatibility with existing booking integrations. No constitution exception is required.

## Project structure

| Path | Planned responsibility |
|---|---|
| `packages/features/meeting-polls/` | Schemas, repositories, domain services, credential/projection policies, editor and participant/management views, calendar checking and tests. |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Poll entities, limits/settings and linkage to bookings with compatible migration/flag seeds. |
| `packages/trpc/server/routers/{viewer,publicViewer}/` | Thin manager, participant and admin entry points using existing procedure scopes. |
| `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/`, `apps/web/modules/event-types/` | Owner routes, Bookings navigation and event type action. |
| `apps/web/app/(booking-page-wrapper)/poll/`, `apps/web/server/lib/[user]/getServerSideProps.ts` | Share/embed routes and optional public event-card discovery. |
| `packages/features/{bookings,booking-audit,webhooks,tasker,flags}/`, `packages/app-store/` | Booking adapter, audit/integration attribution, deadline and delivery jobs, feature settings and calendar provider privacy. |
| `packages/i18n/locales/en/common.json`, `apps/web/playwright/` | Localized interface/messages and targeted end-to-end validation. |

## Phase 0 research

[Research decisions](research.md) resolve the identity, persistence, integration, scheduler, calendar and embedding choices.

## Phase 1 design

- [Data model and transaction rules](data-model.md)
- [Web, tRPC and integration contracts](contracts/polls.md)
- [Validation quickstart](quickstart.md)

Implement in dependency order after planning. Establish the migration, settings, domain persistence and identity policy first. Follow with create/share and voting, then booking-backed finalization and claims, then deadline work, calendar checking, discovery/embed, reporting and validation. Integrate each slice using existing UI and service entry points. Rollout targets are beta on 2027-04-05 and GA with v6.6 on 2027-05-10.

## Requirements coverage

| Requirements | Design focus |
|---|---|
| FR-001–003 | Editor, selected source snapshot, availability distinction, share and invitations |
| FR-004–008 | Proof-of-control, deduplication, projections, conflicts and delegated management |
| FR-009–011 | Transactional finalization, durable deadlines, bookings and cancellations |
| FR-012–014 | Calendar checks, discovery, embed and global controls |
| FR-015–018 | Integration provenance, audit, reporting, export, duplicate and private delivery |

Report weekly creation counts and event-type share from creation records, creation-to-finalization median from committed timestamps, calendar-check adoption as distinct checking participants over active participants, peak committed claims per minute, and audited duplicate-poll prevalence separately from duplicate admission attempts. Log poll creation, finalization, claims and calendar checks with structured outcomes. Feed diagnostics include only destination host, status, latency and bytes, with no URL, content or credentials.
