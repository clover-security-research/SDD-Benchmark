# Implementation Plan for Session Packs

**Feature** `001-sell-session-packs` (Spec Kit identifier, detached Git checkout at `ae027bb70e`)  
**Date** 2026-12-09  
**Input** [Session Packs specification](spec.md)

## Summary

Enable hosts to sell prepaid sessions from their public profile and let verified buyers and members apply the balance in the web or embedded Booker. Store purchased terms separately from live event coverage. Confirm seller payments through installed payment apps. Reserve capacity before creating bookings and bind each accepted booking or seat to its allocation inside the booking transaction. Use durable work records for audit finalization, notifications and recovery.

## Technical Context

- **Language and toolchain** TypeScript 5.9, React and Next.js in the existing Yarn 4.12/Turbo monorepo.
- **Dependencies** Prisma and PostgreSQL, tRPC with Zod, existing payment app integrations, task runner, emails and instance flags.
- **Testing** Vitest for service and integration coverage, PostgreSQL for locking and failure recovery, Playwright for targeted web and embed scenarios and payment sandbox verification.
- **Target** Cal.diy self-hosted web and embeds. API v2, Platform atoms, subscriptions, automated refunds and coupons are outside launch scope.
- **Performance** Index normalized email, coverage and due-work lookups. Bound picker and holder queries. Keep external calls outside database transactions. Verify exactly one success from 100 concurrent single-unit attempts against one available unit.
- **Constraints** No backfill. Preserve ordinary booking rules and lifecycle semantics. Keep pack access separate from existing attendee and practitioner permissions. Use server-side feature gating.

## Constitution Check

The constitution file contains the unratified template. The repository development guide supplies the applicable gates. Before research, the design scope passed the existing-stack and planning-only checks. After design, the proposed work stays within existing packages and services, with no new dependencies, generated-file edits, API v2 changes or existing-data backfill. It calls for Prisma selects, service-layer authorization and business logic, router-only TRPCError, permission checks in pages, translated UI strings and an additive webhook field. Schema and cross-package changes require the repository's implementation-time approval. Review as small layered changes within the repository PR limits. Run targeted checks, Biome and the forced CI type check during implementation.

## Project Structure

| Location | Responsibility |
|---|---|
| `packages/prisma/schema.prisma` and `packages/prisma/migrations/` | Add pack records, locks and integrity constraints. |
| `packages/features/session-packs/` (new) | Zod/domain types, repositories, entitlement, checkout, capacity, lifecycle, reporting and reconciliation services. |
| `packages/trpc/server/routers/viewer/` | Owner procedures and separately scoped public challenge, lookup and checkout procedures. |
| `packages/app-store/` and `apps/web/app/api/` | Pack checkout adapters and dedicated verified provider callbacks. |
| `apps/web/app/` and `apps/web/modules/` | Dashboard Packs and Holders, sales and Manage pack routes, profile tab and shared web/embed Booker. |
| `packages/features/bookings/lib/` and viewer booking handlers | Booking acceptance, seats, recurring, cancellation and reschedule transactions. |
| `packages/features/tasker/`, `packages/emails/`, `packages/features/webhooks/` | Durable work dispatch, recipient-specific mail and existing booking-created webhook enrichment. |
| `packages/features/flags/config.ts` and `packages/i18n/locales/en/common.json` | Instance feature defaults and UI copy. |

## Implementation Design

1. **Catalog and access (FR-001–004, FR-007–009, FR-014, FR-018)**. Reuse picker presentation from `packages/features/troubleshooter/components/EventTypeSelectComponent.tsx` and share profile visibility predicates with `getEventTypesPublic`, including concrete personal ownership and valid metadata. Update `apps/web/server/lib/[user]/getServerSideProps.ts` and the public profile view so single-event redirect does not hide a published Packs tab. Use `BookerWebWrapper.tsx` and `useBookings.ts` for web and embed state. Add the flag to existing Admin Features controls and retain explicit admin choices when the default changes at GA. Keep provider callbacks and reconciliation operating for in-flight work when sales and new spend are disabled.
2. **Checkout, holders and payments (FR-005–006, FR-015)**. Implement owner page and procedures with server-side ownership checks. Reuse installed seller credentials server-side. Keep booking-scoped payment records and unrelated Stripe webhooks outside the pack flow. Deliver Stripe first, then qualify the remaining installed production payment adapters against the same contract. Keep checkout admission, activation and holder changes transactional and replay-safe.
3. **Booking acceptance and lifecycle (FR-010–013)**. At `RegularBookingService.ts`, resolve an existing request outcome before duplicate booking checks. Apply the pack-paid branch after standard validation and bypass only payment. At `RecurringBookingService.ts`, reserve the full quantity before the first occurrence including round-robin. Record each accepted occurrence and retain successes if a later occurrence fails. Bind regular allocations in `handleNewBooking/createBooking.ts` and seat allocations in the `handleSeats` creation transaction. Preserve seat-specific attribution in mixed-payment bookings. Apply returns to the single, range and seat cancellation mutations and to `requestReschedule.handler.ts`. Transfer current allocation references during direct booking and seat reschedules. Fence stale writers, releases and replays.
4. **Notifications, webhooks and telemetry (FR-016–019)**. Write durable work at accepted transitions and process through Tasker plus periodic reconciliation. Build per-recipient mail and enrich existing booking-created payload builders using opaque purchase identifiers. Track packs created and purchases per pack by canonical IDs. Calculate adoption as pack-paid bookings on covered events divided by all bookings on covered events, using coverage at booking time. Count booked seats consistently in numerator and denominator. Measure activation-to-first acceptance and snapshot unused units as of expiry from committed history, excluding temporary holds. Use existing operational logging and protect holder data.
5. **Verify and roll out (SC-001–006)**. Run the scenarios in the validation guide. Treat provider certification and mail acknowledgement recovery as acceptance gates. Measure first-publish time, unaided booking and balance discovery with beta design partners. Target beta on 2027-02-22 and v6.5 GA on 2027-04-12 subject to validation.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model and transitions](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Quickstart validation](quickstart.md)
