# Implementation Plan — Session Packs

**Feature branch** `001-sell-session-packs` · **Checkout** detached at `ae027bb70e` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Let hosts sell prepaid sessions for public event types across the instance. Guests buy through the owner's payment app and use verified email to manage or spend their balance in the web and embedded Booker. Add durable checkout reservations and booking holds so concurrent requests, provider retries and booking lifecycle changes preserve the correct allocation.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and tooling | Strict TypeScript 5.9.3, Yarn 4.12.0, Turbo and Biome |
| Runtime and UI | Next.js 16.4.3 web workspace, React, NextAuth, tRPC with Zod, existing UI components and next-i18next |
| Storage | PostgreSQL via Prisma, additive migration and generated client |
| Processing | Existing provider integrations, booking services, email templates, Tasker and analytics/webhook producers |
| Verification | Vitest unit and PostgreSQL integration tests, targeted web and embed Playwright scenarios and provider sandbox validation |
| Performance | Verified lookups show the panel within two seconds for 95% of representative beta lookups. Use indexed buyer/member lookup and bounded queries for history and booking previews. |
| Scope | Self-hosted web and embeds, cross-instructor coverage, guest purchase and shared redemption, beta/GA rollout. Existing accounts and bookings need no conversion. |

## Constitution Check

**Before research.** `.specify/memory/constitution.md` is an unfilled template. Apply the concrete repository requirements in `AGENTS.md` and `agents/rules/`. Planning changes only feature documentation. Future Prisma schema and multi-package changes require the repository's implementation-stage authorization.

**After design.** The design uses existing dependencies, additive Prisma data, explicit projections through `select`, direct imports, service-owned business rules and translated UI strings. Keep page-level checks and enforce authorization again at every server boundary. Keep credentials and verification secrets internal. Use `ErrorWithCode` in services and `TRPCError` in routers. Split implementation into dependency-ordered review units within repository PR limits. Validate with targeted tests, Biome and `yarn type-check:ci --force` before pushing. No design exceptions identified.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `specs/001-sell-session-packs/` | Plan, research, data model, contracts and validation guide |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Proposed models, constraints and feature defaults |
| `packages/features/session-packs/` | Proposed services, repositories, verification, accounting and recovery |
| `packages/trpc/server/routers/viewer/` | Owner and guest procedures with scoped inputs and responses |
| `apps/web/app/(booking-page-wrapper)/[user]/`, `apps/web/modules/users/` | Profile Packs tab and proposed `[user]/packs/[slug]` sales route |
| `apps/web/app/(booking-page-wrapper)/packs/m/[code]/`, `apps/web/app/(use-page-wrapper)/packs/` | Proposed management and owner pages |
| `apps/web/modules/bookings/components/`, `apps/web/pages/api/book/` | Booker web wrapper and shared booking entry points used by web/embed |
| `packages/features/bookings/lib/`, `packages/trpc/server/routers/viewer/bookings/` | Booking acceptance, seated operations, returns, transfers and host views |
| `packages/app-store/hitpay/`, `packages/features/tasker/`, `packages/emails/` | Sale confirmation, reconciliation, reminder jobs and recipient-specific email |
| `packages/features/flags/`, `packages/features/webhooks/`, `packages/i18n/locales/en/common.json` | Flag registry, booking-created payload and English source translations |

## Implementation Design

1. **Definitions and sales (FR-001–005, FR-018).** Add owner navigation, CRUD, scoped holder access, public event search and profile/sales routes. Resolve public visibility at read time and serialize deletion, archival and pending checkout creation. Use the selected owner's credential and verified settlement. Test provider capability and region/currency support before allowing publication. Preserve payable checkout attempts across archival.
2. **Verified purchase access (FR-006–008, FR-014–015).** Resolve identity from current verified account or guest challenge, recheck current membership and project history through existing booking access checks. Show owner, usage and upcoming sessions in the shared web wrapper. Sort covered purchases first, default to the eligible purchase expiring soonest and use oldest purchase as the tie-breaker. Use the same proof and server endpoints for embeds.
3. **Booking lifecycle (FR-009–013).** Reserve at the shared booking-service boundary. In `RegularBookingService` reserve or reuse a request hold and persist redemption at `handleNewBooking/createBooking.ts` or the seated creation path. In `RecurringBookingService` reserve the full series before dispatch and settle individual successes. Apply pack paid status before the provider payment branch and preserve confirmation and other booking policies. Extend `handleCancelBooking.ts`, seat cancellation/reschedule, host `requestReschedule.handler.ts` and rejection to transact with the accounting service. Pin the active chain head so stale cancellations cannot return a transferred debit. Reconcile with persisted acceptance links after a crash. Preserve seat-level funding when an aggregate booking contains different payment methods.
4. **Notifications and measurement (FR-016–020).** Drive confirmation and reminders from durable intents. Recheck eligibility immediately before sending an expiry or low-balance reminder. Include remaining balance at the relevant transition, with the management link only for entitled recipients. Extend existing BOOKING_CREATED builders, including deferred `BookingWebhookDataFetcher.ts`, with an opaque purchase reference scoped to the funded booking or seat. Emit idempotent analytics for creation, activation, covered booking treatment, first booking and unused expiry. Compute pack-funded share using the same coverage test for the denominator at acceptance and count each accepted booking occurrence once, with seat-level funding available for mixed bookings.
5. **Release.** Retain the 2026-12-18 foundation, 2027-01-14 partner review and 2027-01-29 Booker/embed/email milestones. Register `session-packs` in the Admin Features system with beta default off and partner opt-in from 2027-02-22. Ship the v6.5 default-on policy from 2027-04-12 using persisted override provenance if the current flag row cannot distinguish the prior default from an explicit admin choice. Existing lifecycle recovery runs regardless of flag.

### Design artifacts

[Research](research.md) · [Data model](data-model.md) · [Contracts](contracts/session-packs.md) · [Validation guide](quickstart.md)
