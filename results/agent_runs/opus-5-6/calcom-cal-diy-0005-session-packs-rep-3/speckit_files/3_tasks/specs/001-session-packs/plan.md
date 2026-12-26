# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts sell bundles of sessions on a public page. Clients spend them when booking, after confirming their email once per device.

The feature is a new vertical slice, `packages/features/session-packs`, with small connections to the existing booking code:

- **Balance**: a session is reserved with one conditional SQL update in the same transaction that creates the booking or seat. A database constraint prevents overspending.
- **Evidence**: a redemption row is the only record that a pack paid for a booking. `Booking.paid` stays false, so a mistake leads to a payment request and not a free booking.
- **Returns**: every way of ending a booking calls one exactly-once release operation. A cron job repairs and reports anything missed.
- **Payment**: packs have their own checkout. A purchase becomes active only after the server has asked the payment provider and matched the amount and currency.
- **Privacy**: pack data requires proof of control of the email address. Links and balances never enter calendar events, webhooks or guests' emails.

## Technical Context

**Language/Version**: TypeScript (strict), React and Next.js App Router as used in `apps/web`

**Primary Dependencies**: Prisma 6.16, tRPC 11 (beta), Zod, `@evyweb/ioctopus` for DI, React Hook Form, `@calcom/ui`, existing payment app SDKs. **No new dependencies.**

**Storage**: PostgreSQL. Eleven new tables and no changes to existing columns ([data-model.md](./data-model.md))

**Testing**: Vitest unit tests, Vitest integration tests against Postgres (`VITEST_MODE=integration`), Playwright

**Target Platform**: Self-hosted Linux server, evergreen browsers, and the embed iframe

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Packs shown within 2 seconds for 95% of confirmed clients (SC-008); purchase email within 2 minutes for 95% of buyers (SC-009)

**Constraints**: No change to bookings without a pack (FR-015); no overspending with 50 simultaneous bookings (SC-004); no provider calls while holding a database lock; rate limits that work without Unkey

**Scale/Scope**: 53 functional requirements, 8 user stories, about 10 pages, 6 payment adapters, 13 booking-ending paths. Beta is planned for 2027-02-22

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template. As the spec states, the rules in `CLAUDE.md` and `agents/rules/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; no `features` → `trpc` or `web` imports | Pass | Pass. Hooks and pages are in `apps/web/modules/session-packs` |
| `app-store` does not import `features` | Pass | **Exception**, see Complexity Tracking |
| Prisma only in repositories; `select`, not `include` | Pass | Pass for new code. Hooks in existing handlers call services |
| Services use DI with `moduleLoader` | Pass | Pass |
| DTOs at boundaries, in `packages/lib/dto/` | Pass | Pass |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers | Pass | Pass |
| No breaking API changes | Pass | Pass. Only optional fields are added |
| `credential.key` never returned; no `as any` | Pass | Pass. Keys are read only by the settlement and checkout services |
| Permission checks in `page.tsx` | Pass | Pass, and repeated in every procedure |
| UI text in `common.json` | Pass | Pass |
| At least 80% test coverage of new code | Pass | Pass, planned per PR |
| PRs under 500 lines and 10 files | At risk | Pass with the [delivery plan](#delivery-plan) |
| Ask first: schema changes, several packages | Needs approval | **Open**: nobody was available, so a maintainer must approve the schema in PR 1 |

**Result**: no unjustified violations. The schema approval is needed before merging PR 1, and does not block task planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── trpc-api.md
│   ├── booking-integration.md
│   ├── checkout-provider.md
│   └── ui-and-emails.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                              # New models and enums
└── migrations/<ts>_add_session_packs/         # Tables, checks, partial indexes
    migrations/<ts>_seed_session_packs_feature/

packages/features/session-packs/
├── di/                                        # tokens, modules, containers
├── lib/                                       # email normalization, tokens, validation, origin check
├── repositories/                              # Prisma*Repository.ts, one per aggregate
└── services/
    ├── SessionPackService.ts                  # Definitions, archive, duplicate, delete
    ├── PackCoverageService.ts                 # Search, approval, effective coverage
    ├── PackCheckoutService.ts                 # Start checkout, per-email limit
    ├── PackSettlementService.ts               # Verify payment, activate
    ├── PackPurchaseService.ts                 # Holders, adjust, close
    ├── PackAccessService.ts                   # Codes, device proofs, links
    ├── PackMemberService.ts
    ├── PackHolderViewService.ts               # Panel and Manage pack
    ├── PackBookingService.ts                  # Decide, reserve, carry over, series
    ├── PackRedemptionService.ts               # Release and move
    ├── PackNotificationService.ts             # Emails and booking email blocks
    ├── PackRateLimitService.ts
    ├── PackMaintenanceService.ts              # Cron steps
    └── PackMetricsService.ts

packages/app-store/
├── _utils/packs/                              # Provider types and map
└── {stripepayment,paypal,hitpay,btcpayserver,alby,mock-payment-app}/lib/PackCheckoutProvider.ts

packages/trpc/server/routers/
├── viewer/packs/                              # Owner and approver procedures
└── publicViewer/packs/                        # Buyer, holder and booker procedures

packages/emails/                               # Pack emails and "Paid with pack" block
packages/lib/dto/                              # Pack DTOs

apps/web/
├── app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx
├── app/(booking-page-wrapper)/[user]/packs/embed/page.tsx      # Keeps event types named "packs" working
├── app/(booking-page-wrapper)/booking/packs/{open,manage,checkout}/
├── app/(use-page-wrapper)/event-types/packs/
├── app/api/cron/session-packs/route.ts
├── pages/api/trpc/packs/[trpc].ts
└── modules/session-packs/                     # Views, panel, hooks
```

**Existing files with behaviour changes**

- `packages/features/bookings/lib/`: `service/RegularBookingService.ts`, `service/RecurringBookingService.ts`, `handleNewBooking/createBooking.ts`, `handleNewBooking/checkIfBookerEmailIsBlocked.ts`, `handleSeats/**`, `handleCancelBooking.ts`, `handleConfirmation.ts`, `BookingEmailSmsHandler.ts`, `bookingCreateBodySchema.ts`
- The other booking-ending paths listed in [research R6](./research.md#r6-returning-sessions-exactly-once)
- `apps/web/pages/api/book/{event,recurring-event}.ts`
- Booker web wrapper and form, booking page, bookings list, public profile, navigation, `next.config.ts` headers
- `useHandleBookEvent` in `packages/platform/atoms` gains one optional parameter; the atoms do not use it

**Structure Decision**: one feature slice for business logic, tRPC and web code in their own packages, and payment adapters next to the apps they use. Existing booking files receive calls to pack services, not pack logic.

## Design Highlights

### Booking with a pack

```text
POST /api/book/event { ..., packPurchaseUid }
  → build packAccess from cookie and session, check Origin
  → resolveFunding: proof, membership, status, expiry, coverage, balance
  → price treated as 0 for this booking only
  → existing checks: limits, notice, availability, host confirmation
  → transaction: create booking → reserve session (conditional) → redemption + history
  → emails with a per-recipient pack block, webhook with purchase reference
```

If the reservation fails, the booking is rolled back with it.

### Security

| Risk | Protection |
|---|---|
| Knowing or guessing a holder's email | Proof is required before any lookup. Responses are neutral |
| Sending a known `packPurchaseUid` | It is only a selection. Proof and membership are checked on the server |
| Claiming a booking is already paid or carried over | Only redemption rows are used. Server-only fields are never read from the body |
| Reusing an old booking uid to rebook for free | `Booking.paid` stays false, and a session can be moved only once |
| Forged or altered payment | Provider API lookup with amount, currency and reference match |
| Leaked link in logs, referrers or guest emails | Fragment link, POST-only tokens, separate email argument |
| Removed member keeps access | Membership is checked on every use; link and proofs are revoked |
| Selling a colleague's event types | Approval by the current owner of each event type |
| Finding out who bought a limited pack | Email confirmation before checkout for packs with a limit |
| Cross-site requests using the embed cookie | Origin check on all pack mutations; pack pages cannot be framed |
| Guessing codes, mass email | Single-use codes with 5 attempts, and database rate limits that fail closed |

### Logging

Logs contain ids and a reason code, and no emails, tokens, codes or links. Alerts are useful for: any repaired return, payment problems, settlement failures, and the age of the last successful cron run.

## Delivery Plan

Each PR stays within the size limit and is safe to merge, because the feature is off by default. Generated files, translations and lock files do not count towards the limit.

| PR | Content | Story |
|---|---|---|
| 1 | Schema, constraints, disabled feature switch | – |
| 2 | Repositories, history, rate limiter, DI | – |
| 3 | Pack definitions and own coverage: service and tRPC | US1 |
| 4 | Checkout, settlement, Stripe and mock adapters, cron route | US1 |
| 5 | PayPal, HitPay, BTCPay and Alby adapters (split if too large) | US1 |
| 6 | Owner form, sales page, profile tab, checkout page, purchase email | US1 |
| 7 | Email codes, device proofs, private links | US2 |
| 8 | Reserve, release and carry over: services and Postgres concurrency tests | US2, US3 |
| 9 | Booking creation, single bookings | US2 |
| 10 | Reschedule and all booking-ending paths, single bookings | US3 |
| 11 | Seated bookings: create, cancel, move, merge | US2, US3 |
| 12 | Booking panel, web and embed | US2 |
| 13 | Booking emails, booking page, bookings list label, webhook reference | US2, US3 |
| 14 | Coverage of colleagues: search, approval, notifications | US4 |
| 15 | Manage pack and members | US5 |
| 16 | Holders, adjust, close | US6 |
| 17 | Series | US7 |
| 18 | Low-balance and expiry emails, metrics | US8 |

**Rollout rule**: the switch must stay off until PRs 1–13 are merged. Before PR 17, a pack selected for a series is refused, and the panel is not shown for recurring event types. Colleagues' event types cannot be added before PR 14.

## Testing Strategy

- **Postgres integration**: 50 bookings for one session, cancel against cancel, cancel against reschedule, simultaneous settlement, limits and members, constraints.
- **One test per booking-ending path** in research R6, before and after the start time.
- **Security**: identical responses for known and unknown addresses, forged fields, wrong origin, revoked links, access to another owner's data for every procedure.
- **Leak test**: collect guest emails, webhook payloads, calendar events, task payloads and logs, and check that they contain no pack link.
- **Adapters**: recorded provider responses for paid, pending, wrong amount, wrong currency and network error.
- **Regression**: existing booking, seat, payment, embed and atoms suites pass unchanged.
- **E2E**: user stories 1 to 8 with the mock payment app, including the embed.

Scenarios and the balance check are in [quickstart.md](./quickstart.md).

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001–FR-008 | Pack and coverage services; [research R10](./research.md#r10-coverage-approval-and-discovery) |
| FR-009–FR-015 | [checkout-provider.md](./contracts/checkout-provider.md), research R1, R2, R11 |
| FR-016–FR-023 | `PackAccessService`, research R3, R4 |
| FR-024–FR-032 | [booking-integration.md](./contracts/booking-integration.md), research R5 |
| FR-033–FR-037 | Research R6, R7 |
| FR-038–FR-043 | [trpc-api.md](./contracts/trpc-api.md) |
| FR-044–FR-047 | [ui-and-emails.md](./contracts/ui-and-emails.md), research R8 |
| FR-048–FR-053 | Research R8, R12; `PackHistoryEntry` |

## Open Points for People

1. **Product**: confirm spec decisions 1 to 3, and that buyers of packs with a per-email limit confirm their email before checkout (research R11).
2. **Maintainers**: approve the schema (PR 1).
3. **Operations**: run the new cron route every minute on each deployment.
4. **Payments**: test each adapter against a sandbox account. In particular, check Lightning `verify` support and the hosted Stripe page on connected accounts. An app that fails stays out of the provider map and is not offered in the pack form.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Release calls from `vital`, `wipemycalother` and `hitpay` in `app-store` into `features` | These files cancel bookings directly, and FR-033 covers indirect cancellation | Relying on the cron repair delays the return by 10 minutes or more. Moving the cancellation code is an unrelated refactor. `vital` and `wipemycalother` already import from `features`; the two HitPay files would do so for the first time |
| A second payment interface | The existing one requires a booking | Making it optional changes all payment apps and their webhooks, against FR-015 |
| A counter as well as redemption rows | A single conditional update prevents overspending | Counting rows needs a lock for each booking. The constraint and reconciliation query keep both in step |
| Own rate limiter | FR-020 is mandatory, and the existing one is off without Unkey | Existing limiter allows all requests when it is not configured |
