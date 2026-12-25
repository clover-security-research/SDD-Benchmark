# Implementation Plan: Session Packs

**Feature** `001-session-packs` · **Date** 2026-12-24 · **Input** [Session Packs specification](spec.md). Spec Kit resolved this feature from a detached Git checkout.

## Summary

Sell a fixed number of sessions through the coordinator’s payment account and let verified buyers and members spend them across the selected instructors. Keep the purchase ledger independent of booking payments. Resolve eligibility inside the booking write, so two family members cannot spend the same last session. Use the same Booker for web and embed.

## Technical context

| Area | Design |
|---|---|
| Runtime | Yarn 4.12.0 / Turbo monorepo, TypeScript 5.9.3, Next.js 16.4.3, React 18.2.0. Reuse tRPC, Zod, NextAuth, existing payment apps and email/task dispatch. |
| Storage | PostgreSQL and Prisma 6.16.1. Add pack tables and indexed relationships, with no booking/payment backfill. Enforce uniqueness and balance invariants in the database. |
| Target | Cal.diy web deployment, public profile, shared web/iframe Booker, authenticated seller and instance admin pages. API v2 and Platform atoms remain outside v1. |
| Performance and scale | Index live coverage, normalized holder/member lookup and upcoming uses. Debounce and rate-limit discovery, paginate owner lists and history, batch event/host summaries. Contention is scoped to affected purchases and quota keys. Support 1–100 purchased sessions, five members and cross-instructor use. Validate five-minute publishing in partner review. |
| Verification | Vitest for policy, PostgreSQL integration tests for races and rollback, targeted Playwright web and embed journeys, provider sandbox callbacks, email capture, Biome and CI type check. |

## Constitution check

**Before research — pass.** The constitution in this checkout is an unratified template. Its example principles supply no project gates. The supplied AGENTS.md governs repository integration and review size. Planning only creates feature documentation.

**After design — pass.** The design uses existing packages, additive migrations, selective Prisma reads, policy in services, typed boundaries, permission checks in pages and handlers, translated UI strings and ordinary booking controls. Deliver the layers below as dependent review slices, subdividing by provider or booking path to stay under 500 changed code lines and 10 code files per PR. Implementation will require the repository’s schema and cross-package approvals. This planning step makes neither change.

## Project structure

| Repository location | Responsibility |
|---|---|
| `packages/prisma/schema.prisma` and `packages/prisma/migrations/` | Purchase, coverage, claim, history, idempotency and delivery constraints. |
| `packages/features/session-packs/` (new), `packages/trpc/server/routers/` | Separate persistence and domain services. Thin seller, verified holder and public procedures. Map service ErrorWithCode to tRPC errors. |
| `packages/features/flags/config.ts`, `apps/web/app/(use-page-wrapper)/` | Global admin toggle, Packs navigation, editor and holder administration. |
| `apps/web/app/(booking-page-wrapper)/`, `apps/web/modules/users/` | Public listing, offer and private management pages. Adjust profile SSR redirect when a seller has packs. |
| `packages/app-store/`, `packages/types/PaymentService.d.ts` | Purchase checkout, seller-scoped provider confirmation and reconciliation. Use app-store tooling for any generated registry updates. |
| `apps/web/modules/bookings/`, `packages/features/bookings/Booker/`, `packages/features/bookings/lib/` | Shared form, success display, funding policy, persistence, recurring and seat lifecycle. |
| `packages/emails/`, `packages/features/webhooks/`, `apps/web/app/api/tasks/cron/`, `packages/i18n/locales/en/common.json` | Recipient-specific content, replayable notifications, booking metadata and strings. |

Design artifacts in this directory are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Integration sequence

1. **Persistence and release control (FR-019–020).** Introduce additive storage and global feature flag. Default off in beta, enable partner instances on 2027-02-22, default on at v6.5 GA on 2027-04-12. Record explicit admin overrides separately from rollout defaults. Gate sales, discovery and new funding server-side. Preserve management, reconciliation, carries and returns for existing obligations.
2. **Offers and sales (FR-001–006).** Build owner editor using private-link/workflow picker conventions and live profile visibility. Add public pages and standalone checkout adapters. Activate only from authoritative provider settlement or authorized offline sale. Return a pending receipt until activation, dispatch buyer mail once, and retain immutable terms.
3. **Holder access and support (FR-007–009, 014–015).** Bind email proof to the initiating client and clear it on address change. Implement role-scoped history, membership and adjustment contracts. Use live coverage even for archived packs. Carry explicit purchase selection from Manage pack into the shared Booker.
4. **Acceptance (FR-010–012).** Thread a server-resolved funding choice through RegularBookingService, including initial confirmation policy, duplicate detection, first seat and existing seat early-return paths. Reuse availability, limits and verification checks. Extend the transaction in handleNewBooking/createBooking and seat writers to commit the accepted unit and claim together. Suppress charge/no-show collection only for a funded unit. RecurringBookingService reserves the requested count before submitting occurrences. Return stable per-occurrence results across retries. Emit downstream side effects only after commit.
5. **Lifecycle (FR-013, 016).** Cover handleCancelBooking, individual seat removal, bulk cancellation and the independent requestReschedule.handler path. Use database time at cancellation, inclusive of start. Ordinary moves atomically supersede and replace claims, including seat merges and moves after expiry. Preserve booking confirmation requirements and each actor’s existing booking rights.
6. **Communications and measures (FR-017–018, 020–021).** Render from committed snapshots in BookingSuccessCard and the attendee/organizer email templates. Replace the shared payment block and authorize every management link for its actual recipient. Enqueue one low-balance notice per transition to one and one expiry notice per purchase/expiry instant, rechecking remaining sessions before expiry mail. Project events into existing reporting with stable event IDs. Count unique pack creations, activated purchases by pack, and funded units divided by all booking units covered at acceptance (count each seat/occurrence once across overlapping offers). Measure elapsed time from activation to first accepted use and unused sessions as of expiry from timestamped ledger entries. Exclude raw email and private URLs. Add purchase metadata to existing booking-created notifications only.

Implement and exercise each layer behind the flag before enabling the rollout. Coupons, subscriptions, per-member caps, cash-value instruments and automated refunds are outside this design.
