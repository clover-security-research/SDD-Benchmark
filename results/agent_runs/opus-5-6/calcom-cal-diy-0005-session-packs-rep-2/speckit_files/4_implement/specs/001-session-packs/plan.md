# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts sell bundles of sessions; clients spend them when booking, identified by an email they have proved they control.

The work is a new vertical slice, `packages/features/session-packs`, plus small changes to the booking flow:

- **Payment**: buyers pay on the payment app's hosted checkout. We activate the purchase after asking the provider whether it was paid, not from a webhook, because the Stripe webhook is disabled in this edition.
- **Balance**: a session is reserved under a row lock before the booking is created, and attached to the booking in the same transaction that creates it.
- **Reschedule and cancel**: sessions are carried over or returned at each place a booking changes. A reconciler covers any other route.
- **Identity**: a one-time code, personal link or verified account gives a proof that the browser remembers for 90 days.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node 22 in this environment

**Primary Dependencies**: Next.js 16 (App Router, plus existing Pages API routes), React 18, tRPC 11, Prisma 6.16, Zod 3, `@evyweb/ioctopus` for dependency injection, existing payment apps. No new dependencies

**Storage**: PostgreSQL through Prisma; nine new tables, no backfill

**Testing**: Vitest unit and integration tests (integration against PostgreSQL), Playwright end-to-end tests

**Target Platform**: `apps/web` in current browsers, including inside third-party iframes

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Pack panel within 1 second for 95% of recognised emails (SC-007); purchase email within 2 minutes for 95% (SC-008)

**Constraints**: Balance never negative or overspent under concurrency; no pack information without proof; existing booking and API behaviour unchanged without a pack; PRs under 500 lines and 10 code files

**Scale/Scope**: 8 user stories, 50 requirements, 6 new page areas, 5 payment apps. Up to 100 sessions per pack and 5 members per purchase

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. These come from `CLAUDE.md` and `agents/rules/`.

| Gate | Before research | After design | How it is met |
|---|---|---|---|
| Vertical slice; no `features → trpc` or `app-store → features` imports added | Pass | Pass | Provider methods do not touch the database; tRPC hooks live in `apps/web/modules` |
| Prisma only in repositories; `select`, not `include` | Pass | Pass | New repositories; services receive them by injection |
| DTOs at boundaries; no `credential.key` exposed | Pass | Pass | DTOs in `packages/lib/dto/` |
| `ErrorWithCode` outside tRPC | Pass | Pass | One new code for refusals |
| No breaking API changes | Pass | Pass | Only optional fields; API v2 endpoints unchanged, internal wiring only |
| No quadratic work | Pass | Pass | Indexed lookups; batch label lookup for lists |
| Tests, at least 80% of new code | Pass | Pass | See [quickstart.md](./quickstart.md) |
| Small PRs | Pass | Pass | 18 increments below |
| Ask first: schema and multi-package changes | Noted | Noted | Inherent to the feature. Nobody was available to ask, so reviewers should approve the schema in PR 1 |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── booking-integration.md
│   ├── payment-provider.md
│   ├── trpc.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
packages/features/session-packs/
├── di/                      # tokens, modules, containers
├── lib/                     # link codes, email normalisation, constants
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts      # locks and counter updates
│   ├── PrismaSessionPackRedemptionRepository.ts
│   ├── PrismaSessionPackAccessRepository.ts
│   ├── PrismaSessionPackEmailProofRepository.ts    # challenges and proofs
│   ├── PrismaSessionPackNotificationRepository.ts
│   └── PrismaSessionPackAuditRepository.ts
└── services/
    ├── SessionPackService.ts                       # definitions
    ├── SessionPackApprovalService.ts
    ├── SessionPackPurchaseService.ts               # checkout, settlement, owner tools
    ├── SessionPackAccessService.ts                 # links, members
    ├── SessionPackEmailProofService.ts
    ├── SessionPackBookingService.ts                # reserve, attach, carry over, return
    ├── SessionPackReconciliationService.ts
    └── SessionPackNotificationService.ts

packages/lib/dto/SessionPackDto.ts
packages/prisma/migrations/<timestamp>_add_session_packs/
packages/prisma/migrations/<timestamp>_seed_session_packs_feature/
packages/trpc/server/routers/viewer/sessionPacks/
packages/trpc/server/routers/publicViewer/sessionPacks/
packages/emails/templates/session-pack-*.ts, src/templates/SessionPack*.tsx

apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx
apps/web/app/(booking-page-wrapper)/[user]/packs/embed/page.tsx
apps/web/app/(booking-page-wrapper)/packs/{m/[code],purchase/[token]}/page.tsx
apps/web/app/(use-page-wrapper)/(main-nav)/packs/{,new,[id],requests}/page.tsx
apps/web/app/api/cron/session-packs/route.ts
apps/web/pages/api/trpc/sessionPacks/[trpc].ts
apps/web/modules/session-packs/{views,components,hooks}/
apps/web/playwright/session-packs.e2e.ts
```

Existing files changed:

```text
packages/prisma/schema.prisma
packages/types/PaymentService.d.ts
packages/app-store/{stripepayment,paypal,hitpay,btcpayserver,alby,mock-payment-app}/lib/PaymentService.ts
packages/lib/errorCodes.ts
packages/i18n/locales/en/common.json
packages/features/flags/config.ts
packages/features/tasker/{tasker.ts,tasks/index.ts}
packages/features/bookings/lib/service/{RegularBookingService,RecurringBookingService}.ts and their di modules
packages/features/bookings/lib/handleNewBooking/{createBooking,checkIfBookerEmailIsBlocked}.ts
packages/features/bookings/lib/handleSeats/{handleSeats.ts,create/,cancel/,reschedule/}
packages/features/bookings/lib/{handleCancelBooking,handleConfirmation,BookingEmailSmsHandler}.ts
packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx
packages/features/{credentials/handleDeleteCredential.ts,users/lib/deleteUser.ts}
packages/platform/atoms/hooks/bookings/useHandleBookEvent.ts        # one optional value
packages/platform/libraries/bookings.ts                             # export for API v2
apps/api/v2/src/lib/{modules,services,repositories}/                # NestJS providers
packages/trpc/react/shared.ts
packages/trpc/server/routers/viewer/bookings/{confirm,requestReschedule,get}.handler.ts
packages/emails/email-manager.ts and booking email templates
apps/web/pages/api/book/{event,recurring-event}.ts
apps/web/modules/bookings/**                                         # Booker, list, confirmation page
apps/web/modules/users/views/users-public-view.tsx, apps/web/server/lib/[user]/getServerSideProps.ts
apps/web/modules/shell/navigation/Navigation.tsx
apps/web/vercel.json, apps/web/next.config.ts                        # cron entry, headers
```

**Structure Decision**: One feature package holds all pack rules. The booking code depends on it only through `SessionPackBookingService` ([contract](./contracts/booking-integration.md)), and with no pack selected or held that service returns "no coverage". Host and public tRPC routers are separate so that public code cannot reach owner operations.

## Delivery Order

Each row is one PR, behind the flag. If one exceeds the size limit, split it along its commas.

| PR | Content | Stories |
|---|---|---|
| 1 | Schema, constraints, flag | All |
| 2 | Pack and purchase repositories, audit | All |
| 3 | Redemption repository, reserve, attach, release, return, with concurrency tests | 2, 3 |
| 4 | Pack definitions and approvals: services and host router | 1, 4 |
| 5 | Provider contract, mock app, checkout and settlement | 1 |
| 6 | Stripe and PayPal | 1 |
| 7 | HitPay, BTCPay and Alby | 1 |
| 8 | Personal links, outbox, "Pack purchased" email | 1 |
| 9 | Host pages: list, editor, navigation | 1 |
| 10 | Sales page, profile tab, checkout return page | 1 |
| 11 | Codes, proofs, public router | 2 |
| 12 | **Reschedule, cancel, reject, request reschedule, reconciler** | 3 |
| 13 | **Booking with a pack**: routes, `RegularBookingService`, webhook identifier | 2 |
| 14 | Booker panel, embed, confirmation page, list label | 2 |
| 15 | Booking emails | 2, 3 |
| 16 | Approval pages and email, owner's holder tools | 4, 6 |
| 17 | Manage pack page, members | 5 |
| 18 | Recurring, seats, reminders | 7, 8 |

- **PR 12 comes before PR 13** so that no pack booking can exist before cancelling and rescheduling handle it correctly.
- Until PR 18, reservation refuses recurring and seated event types.
- PRs 6 and 7 can be done alongside 8–11.
- PR 12 also wires API v2, so sessions stay correct when bookings are rescheduled or cancelled through it.
- Each PR includes its own unit and integration tests. End-to-end tests arrive with PRs 10, 14 and 17.

**Milestones**: PRs 1–10 for the design-partner review (2027-01-14), 11–15 for the Booker, embed and emails (2027-01-29), 16–18 for beta (2027-02-22). A final migration turns the flag on for GA (2027-04-12).

## Points Needing Attention

| Risk | Mitigation |
|---|---|
| `RegularBookingService` is about 2,700 lines and serves every booking | Few insertion points; existing booking tests must pass unchanged |
| A returned session still gives a free booking, because reschedules copy `paid` | Explicit rule in the contract, tested in quickstart scenario 4 |
| API v2 builds the booking service itself and could miss the pack dependency | Required dependency, so the type check fails; an API v2 reschedule test |
| A new cancellation route forgets to return sessions | Reconciler, also run whenever a purchase is read |
| Alby may not allow payment to be verified | Not offered for packs if so (R2) |
| Deleting a pack owner's account deletes their packs and purchases | Existing account behaviour; audit records remain. Warn the owner before deletion |
| `/packs` hides a user with the username `packs` | Check before rollout |
| The 2026-12-18 milestone has passed, and proof and approval add scope | Review the remaining dates with the PRD's owners |

## Decisions Made Without Confirmation

These go beyond the spec and should be reviewed:

1. Payment is confirmed by querying the provider; webhooks are not used (R1).
2. Packs with a purchase limit ask every buyer to confirm their email, so that the limit does not reveal who has bought (R11).
3. A personal link does not satisfy an event type's own email verification rule (R4).
4. Only the organizer can reschedule a pack booking under a different attendee email (R6).
5. If a host moves a seated class after it started, its sessions stay used and clients are not charged again.
6. Practitioners with approval requests see "Packs" in navigation even without a payment app.
