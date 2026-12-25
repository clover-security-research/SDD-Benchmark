# Implementation Plan: Session Packs

**Branch** `001-session-packs` | **Date** 2026-12-24 | **Spec** [Session Packs](spec.md)

**Input** `specs/001-session-packs/spec.md`. Setup resolved this feature directory on detached HEAD. The specification's cancellation-reason-requirement label conflicts with setup and is left unchanged.

## Summary

Sell prepaid sessions through the seller’s connected payment app or offline issuance. Bind access to verified email and current relationships. Commit each credit with its booking or seat, preserving a traceable chain across moves. Share the booking experience across web and embed.

## Technical Context

- **Language/Version** Strict TypeScript 5.9.3, Yarn 4.12.0 and Turbo.
- **Primary Dependencies** Next.js 16.4.3 App Router, React, Tailwind, NextAuth, tRPC, Zod, Prisma 6.16.1 and existing payment, email and webhook integrations.
- **Storage** PostgreSQL transactions, additive migrations and indexed reconciliation work.
- **Testing** Vitest unit and PostgreSQL integration tests, targeted Playwright web and embed scenarios, Biome and type checks.
- **Target Platform** Cal.diy Node server, browser and embedded booker.
- **Project Type** Existing full-stack monorepo.
- **Performance Goals** One lookup after 400 ms idle, indexed email and coverage queries, no external I/O under balance locks. Validate usability and concurrency against SC-001–005.
- **Constraints** No new dependencies, accounts or redemption codes. Exclude API v2, Platform atoms, calendar text, coupons, subscriptions, gifting, per-member caps, revenue sharing and automated refunds.
- **Scale/Scope** Instance-wide discovery, 1–100 original sessions, buyer plus five members, six-instructor pilot and 100 competing last-credit trials.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no enforceable principles. Apply AGENTS.md and the specification. This step writes planning documents only.

**After design — pass.** Use direct imports, type-only imports, minimal Prisma select projections, services for policy, ErrorWithCode mapped to TRPCError at routers, page.tsx permission checks plus server authorization, and translated UI strings. No generated file edits. Obtain repository-required approval before later schema and multi-package edits or full E2E runs. Split delivery into focused reviews under 500 changed code lines and 10 code files each.

## Project Structure

### Documentation (this feature)

- [research.md](research.md) records Phase 0 decisions and alternatives.
- [data-model.md](data-model.md) defines persistence, locking and state transitions.
- [contracts/session-packs.md](contracts/session-packs.md) defines interfaces and disclosure rules.
- [quickstart.md](quickstart.md) describes validation after implementation.

### Source Code (repository root)

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/{flags,session-packs,bookings,webhooks}/
packages/trpc/server/routers/{viewer,publicViewer}/
packages/app-store/
packages/emails/
packages/i18n/locales/en/common.json
apps/web/app/{(booking-page-wrapper),(use-page-wrapper),api/cron}/
apps/web/modules/bookings/components/
apps/web/playwright/
```

**Structure Decision** — Add session-packs services, repositories and colocated tests within features. Keep transport adapters thin and reuse shared booking components.

## Implementation sequence

1. **Foundation and sales (FR-001–008).** Deploy additive storage and global flag first. Expose Packs to payment-connected users even without events. Build owner editor, public profile and sales page, then provider adapters, settlement reconciliation and offline issuance. Preserve live coverage by event id and immutable commercial terms. Require provider parity before rollout.
2. **Access (FR-009–014).** Integrate verification and management with the shared Booker.tsx and BookEventForm/BookingFields.tsx. Clear stale requests on identity change. Treat selection as intent only. Keep existing confirmation, verification, limits, minimum notice and capacity checks.
3. **Spend (FR-015–017).** Pass server-resolved context through bookingCreateBodySchema.ts and lib/service/RegularBookingService.ts under packages/features/bookings. Join handleNewBooking/createBooking.ts and first seat creation in one transaction. Apply the same primitive to handleSeats/handleSeats.ts for additional seats. RecurringBookingService reserves the complete cost and finalizes each successful unit. Mark individual pack bookings paid and derive mixed-seat payment per seat. Skip handlePayment only for committed pack use. Pending approval consumes credit. Retry enrichment independently of confirmation.
4. **Lifecycle (FR-018–020).** Transfer in the original cancellation and replacement transaction without rechecking new-spend expiry. Preserve ordinary moves after closure or disablement. Roll back both sides on failure. Centralize pre-start returns in cancellation writes including handleCancelBooking.ts, series, handleSeats/cancel/cancelAttendeeSeat.ts and viewer/bookings/requestReschedule.handler.ts. Return rejected approvals through confirm.handler.ts. Host requests require fresh selection. Expose seller-only Holders and audit history.
5. **Delivery and measurement (FR-021–023).** Connect BookingEmailSmsHandler.ts and getWebhookPayloadForBooking.ts to recipient-scoped projections. Run protected reconciliation and delivery workers with leased retries and alerts for stuck attempts. Schedule expiry notices seven days before expiry. Record offer creations including later deletions, activations per offer, covered booking units with pack use divided by all covered units using coverage at creation, activation-to-first-use latency and unused credits at expiry. Deduplicate by stable ids, exclude transfers from new uses and omit personal data.
6. **Release.** Follow [release dates](research.md) after [validation](quickstart.md). Disable the flag to hide surfaces and block sales and spends. Keep existing booking controls, settlement, reconciliation, audit and returns running. Retain tables and history during rollback.

## Complexity Tracking

No constitutional exceptions.
