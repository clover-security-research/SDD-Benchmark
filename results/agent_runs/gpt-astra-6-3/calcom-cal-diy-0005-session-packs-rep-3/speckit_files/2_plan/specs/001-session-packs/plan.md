# Implementation Plan: Session Packs

**Branch**: `001-session-packs` (Spec Kit identifier, detached Git HEAD) | **Date**: 2026-12-24 | **Spec**: [Session Packs](spec.md)

**Input**: `specs/001-session-packs/spec.md`. The checkout label in the draft differs from setup-plan output. Use the directory selected by Spec Kit.

## Summary

Sell prepaid appointments across consenting practitioners. Separate purchase settlement from appointment payment. Commit a claim alongside each booking or seat so concurrent family members cannot overspend. Defer reporting and delivery to retryable workers. Use the same identity and redemption policy on web and embed.

## Technical Context

- **Language/Version** — Strict TypeScript 5.9.3, Yarn 4.12.0 and Turbo.
- **Primary dependencies** — Next.js 16.4.3 App Router, React 18.2, Tailwind, NextAuth, tRPC 11 beta, Zod, existing payment apps and email services.
- **Storage** — PostgreSQL and Prisma 6.16.1, additive migration with indexes and checks. No historical conversion.
- **Testing** — Vitest for services and contracts, real PostgreSQL for transactional tests, Playwright for web and embedded flows.
- **Target platform** — Self-hosted Cal.diy web server, browsers and embedded booker, scheduled server jobs.
- **Project type** — Full-stack monorepo feature.
- **Performance goals** — One lookup after 400 ms idle, indexed email and coverage reads, batched previews, paginated search and history. No provider I/O or deferred reporting in booking transactions. Exactly one winner in each of 100 final-credit races.
- **Constraints** — No buyer account or redemption code entry. Preserve normal booking controls and ordinary payment flows. Exclude API v2, Platform atoms, subscriptions, gifts, coupons, cash balances, per-member caps and in-product refunds.
- **Scale/scope** — Instance-wide discovery, 1–100 initial sessions, buyer plus five members, six-instructor pilot. No assumed traffic quota.

## Constitution Check

The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and the feature requirements.

| Gate | Before research | After design |
|---|---|---|
| Scope and approvals | Pass, planning only | Pass, Markdown only. Obtain schema and cross-package approval before implementation and approval before full build or E2E suites. |
| Repository conventions | Pass, existing stack | Pass, no new dependencies. Use direct imports, type imports, explicit Prisma selects, service policy, ErrorWithCode and router-only TRPCError. |
| Privacy and accounting | Pass, verified identity and no overspend required | Pass, scoped proof, current authorization, transactional claims and replay checks in contracts. |
| Reviewability | Pass, staged delivery | Pass, split layers below further to stay under 500 changed code lines and 10 code files per draft PR. |

## Project Structure

### Documentation (this feature)

- `specs/001-session-packs/plan.md`
- [Phase 0 decisions](research.md)
- [Phase 1 model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)

### Source Code (repository root)

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/{flags/,session-packs/,bookings/lib/}
packages/trpc/server/routers/viewer/{packs/,bookings/}
packages/app-store/{_utils/payments/,provider-specific directories}
apps/web/app/{(booking-page-wrapper)/[user]/,(use-page-wrapper)/,api/cron/}
apps/web/modules/{bookings/,session-packs/}
packages/emails/src/templates/
packages/i18n/locales/en/common.json
apps/web/playwright/
```

**Structure decision** — Add session-packs services, transaction-aware repositories and colocated tests. Keep tRPC handlers thin. Use page.tsx for page permissions and repeat authorization in services. Add English translations for every UI and email string. Use existing shared booker controls and embed rendering.

## Integration sequence

1. **Foundation and offers (FR-01–05)**. Introduce schema, flag and grants first. Gate navigation on installed payment app and instance enablement. Provide owner editor, practitioner approvals, profile tab and grouped public page. Invalidate cached listings on edits, visibility changes, revocation and flag changes. Revalidate server-side regardless of cache.
2. **Sales (FR-06–07, FR-17)**. Implement one allocation service for manual and provider purchases. Connect adapters independently behind the flag. Add Holders, adjustments and closure. Keep management available to existing sellers after app removal through authorized direct access.
3. **Identity and selection (FR-08–12)**. Deliver proof, management and roster endpoints before attaching lookup to apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx and BookEventForm.tsx. Pass selection through bookingCreateBodySchema.ts. Treat preferred reference as a hint only.
4. **Booking writes (FR-13–14)**. In packages/features/bookings/lib/service/RegularBookingService.ts preserve verification, notice, capacity, limits and confirmation. Resolve pack payment before ordinary payment dispatch. Pass server-derived context to handleNewBooking/createBooking.ts. Bring first-seat persistence into its transaction and wrap subsequent handleSeats/handleSeats.ts writes with the same claim service. Avoid marking unrelated seats paid. RecurringBookingService.ts preflights the series and commits per occurrence. Roll back claims on failed writes. After commit retry downstream work without undoing payment.
5. **Changes (FR-15–16)**. Integrate handleCancelBooking.ts including bulk changes, handleSeats/cancel/cancelAttendeeSeat.ts and viewer/bookings/{confirm,requestReschedule}.handler.ts. Return on actual cancellation through start, rejection or host request. Capture seat identity before deletion. Ordinary same-event moves transfer a live claim atomically with replacement even after closure, expiry or disablement. Skip generic cancellation returns during transfer. A cancelled original without a live claim requires fresh eligibility.
6. **Delivery and reporting (FR-18–20)**. Connect BookingEmailSmsHandler.ts and recipient templates, existing booking-created serialization and cron. Retry failed projections from facts, log safe operation IDs and alert on stale leases, mismatched counters or unresolved settlements. Rebuild projections without replaying debits. Report distinct created offers, activated sales by pack, pack-paid share of covered occurrence/seat creations, first redemption time minus activation and total less committed immediately before expiry. Exclude moves from new creations. Count overlapping coverage once per target. Use aggregate reports without email or code.

## Release controls

Review design by 2027-01-14 and validate web, embed and email by 2027-01-29. Default off in beta. Enable partner instances on 2027-02-22. Set default on for v6.5 GA on 2027-04-12 while preserving explicit admin choices. Gate rollout on [pilot checks](quickstart.md). Disable to roll back new sales and spending, hide entry points and keep existing bookings, moves, returns, reserved settlement and reconciliation intact. Retain financial data.

## Complexity Tracking

No gate exceptions. Separate payment records and durable claims address existing booking foreign keys and concurrency requirements documented in [research](research.md).
