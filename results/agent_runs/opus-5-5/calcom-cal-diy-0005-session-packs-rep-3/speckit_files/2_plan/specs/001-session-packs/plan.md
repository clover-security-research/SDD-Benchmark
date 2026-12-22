# Implementation Plan: Session Packs — sell sessions in bundles

**Branch**: `001-session-packs` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Hosts define **session packs**: a number of sessions, a price, a validity period, a payment app, and the event types the pack covers. Clients buy a pack on a public sales page through the host's installed payment app, then spend sessions when booking. Clients are identified by an email they prove they control with the Booker's existing one-time code; no account or pack code is needed.

The technical approach:

- **New vertical slice** `packages/features/session-packs`, with repositories, services and DI. It has Prisma models of its own (`SessionPack`, `PackCoverage`, `PackPurchase`, `PackMember`, `PackRedemption`, `PackAdjustment`, `PackAuditEntry`). It does not reuse the booking-bound `Payment` model.
- **Pack checkout** goes through a new, small `IPackCheckoutService` adapter (Stripe, PayPal, mock). Activation is verified by pulling the result from the provider on return, because the Stripe webhook is a stub in this edition. The confirmed amount and currency must match the snapshot.
- **Email proof**: the existing TOTP booker code is exchanged for a short-lived HMAC **pack access token**. Every pack lookup and pack booking requires it.
- **Atomic redemption**: a conditional `UPDATE … WHERE sessionsUsed <= total - n` runs inside the booking's own Prisma transaction (`saveBooking`, `createNewSeat`). Recurring series reserve sessions first, then convert them per occurrence. A DB `CHECK` constraint and a partial unique index back this up.
- **Exactly-once returns**: sessions come back through idempotent redemption state transitions (`USED → RETURNED` / `USED → CARRIED_OVER`) called from every cancel, reject and request-reschedule path. Reschedules carry the session over in the same transaction that cancels the original.
- **Cross-host coverage** requires the other event-type owner's approval.
- The whole feature sits behind the `session-packs` instance flag.

The rationale for every choice is in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js (repository default)

**Primary Dependencies**:
- Next.js 16 (App Router pages + `pages/api` tRPC endpoints), React 18
- tRPC 11 and Zod 3.25
- Prisma 6.16 (PostgreSQL)
- `@evyweb/ioctopus` DI (`packages/features/di`)
- `packages/emails` (React email templates)
- otplib TOTP (existing booker codes)
- Unkey rate limiter (`checkRateLimitAndThrowError`)
- Existing payment apps' SDK/HTTP clients (Stripe, PayPal)
- **No new dependencies**: the token uses `node:crypto` HMAC and the manage code uses `node:crypto` `randomBytes`

**Storage**: PostgreSQL via Prisma. Seven new tables and five enums. One migration adds the tables, a raw-SQL `CHECK` constraint and a partial unique index. A second migration seeds the `session-packs` feature row (see [data-model.md](./data-model.md))

**Testing**:
- Vitest unit tests, colocated `*.test.ts`
- Booking-flow tests with `@calcom/testing/lib/bookingScenario` (`packages/features/bookings/lib/handleNewBooking/test/`, `handleCancelBooking/test/`, `handleSeats/test/`)
- DB-backed `*.integration-test.ts` for concurrency and reconciliation (`VITEST_MODE=integration`)
- tRPC handler tests next to the handlers
- Playwright E2E for the purchase → book → cancel happy path (run only with the `ready-for-e2e` label)

**Target Platform**: The Cal.diy web app (`apps/web`) and its embed. Explicitly not API v2 or Platform atoms (spec Assumptions → Out of scope)

**Project Type**: Web application inside a Yarn/Turbo monorepo (`apps/web` + `packages/*`)

**Performance Goals**:
- Pack lookup (`listForBooker`) p95 < 150 ms with indexed queries (`buyerEmail,status`, `PackMember.email`)
- Pack redemption adds one conditional `UPDATE` and one `INSERT` to the existing booking transaction (< 10 ms added)
- No O(n²) work: coverage checks use a `Set`/indexed lookup, and Holders is cursor-paginated

**Constraints**:
- Sessions in use never exceed the total, under concurrency, recurring series and seats (SC-003)
- Sessions are returned exactly once (SC-004)
- No pack data before email proof (SC-005)
- No cross-host use without approval (SC-006)
- Additive, non-breaking changes to the booking body and webhook payload
- PRs < 500 lines and < 10 code files each
- No `as any`
- Prisma only in repositories
- `select`, never `include`
- `credential.key` never leaves the checkout adapter

**Scale/Scope**:
- Hosts may own tens of packs, and each pack up to thousands of purchases. Holders is paginated at 100 per page
- ≤ 50 covered event types per pack, ≤ 5 members per purchase, ≤ 100 sessions per pack
- 7 user stories, 39 functional requirements
- About 6 pages/views, 2 tRPC routers (≈ 22 procedures), 4 emails, 1 cron route, and around 10 booking-pipeline touch points

All Technical Context unknowns were resolved in [research.md](./research.md) (R1–R20). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` has not been ratified yet; it is still the template. Per research R1, the gates are the rules the repository already enforces in `CLAUDE.md` and `agents/rules/`.

| # | Gate (source) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|---|
| G1 | Vertical slices & feature boundaries (`architecture-vertical-slices`, `architecture-feature-boundaries`) | ✅ | ✅ | All domain code is in `packages/features/session-packs`. Bookings call only `SessionPackEligibilityService` / `SessionPackRedemptionService` |
| G2 | No circular deps: lib ← app-store ← features ← trpc ← web (`architecture-circular-dependencies`) | ✅ | ✅ | The checkout interface is in `packages/types`. Adapters are in app-store. App-store calls into packs only through a `packages/lib` interface or registry (contracts/booking-integration §3, http-routes §3). No `@calcom/trpc` in features |
| G3 | Repository pattern, Prisma only in repositories, no business logic there (`data-repository-pattern`, `data-repository-methods`) | ✅ | ✅ | `PrismaSessionPackRepository`, `PrismaPackPurchaseRepository`, `PrismaPackRedemptionRepository`, `PrismaPackAuditRepository`. The rules live in services. Transaction-scoped repository methods accept a `tx` client |
| G4 | DTOs at boundaries, in `packages/lib/dto`, string-literal unions (`data-dto-boundaries`) | ✅ | ✅ | See the data-model DTO list. tRPC returns DTOs only |
| G5 | `select` over `include`; never expose `credential.key` (`data-prefer-select-over-include`) | ✅ | ✅ | All queries `select`. `key` is selected only inside `BuildPackCheckoutService` |
| G6 | DI via moduleLoader (`patterns-dependency-injection`) | ✅ | ✅ | `packages/features/session-packs/di/{tokens.ts, *.module.ts, *.container.ts}`, spread into `DI_TOKENS` |
| G7 | Errors: `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | ✅ | ✅ | New `ErrorCode` entries: `SessionPackNotUsable`, `SessionPackVerificationRequired`, `SessionPackHasPurchases`, `SessionPackPurchaseLimitReached`, `SessionPackMemberLimitReached` |
| G8 | Permission checks in `page.tsx`, never `layout.tsx` | ✅ | ✅ | contracts/http-routes §1 |
| G9 | i18n for all UI strings (`common.json`) | ✅ | ✅ | All new keys go in `packages/i18n/locales/en/common.json` |
| G10 | No breaking API changes (`api-no-breaking-changes`) | ✅ | ✅ | Only optional booking body fields and an optional webhook field are added. No change to API v2 contracts |
| G11 | Performance: no O(n²), Day.js only where timezone matters (`performance-*`) | ✅ | ✅ | Set-based coverage checks and indexed lookups. Expiry uses native `Date` arithmetic |
| G12 | Tests: ≥ 80% coverage for new code (`testing-coverage-requirements`) | ✅ | ✅ | Unit tests per service, booking-scenario tests per story, integration tests for concurrency and reconciliation |
| G13 | Don't modify `*.generated.ts` (`patterns-app-store`) | ✅ | ✅ | `packCheckoutServices.ts` is hand-written |
| G14 | PR size < 500 lines / < 10 files | ⚠️ | ✅ | The feature is too large for one PR, so it is split into the ordered slices below. Each slice is within the limits |
| G15 | "Ask first": schema changes, new dependencies, multi-package changes (`CLAUDE.md` Boundaries) | ⚠️ | ⚠️ (recorded) | The schema change and multi-package change are inherent to the spec. Nobody was available to ask, so they are recorded here and flagged for reviewer sign-off on slice 1. There are no new dependencies |

**Result**: PASS. G14 is resolved by slicing. G15 is not a violation but a required human acknowledgement before slice 1 merges, recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-session-packs-authed.md
│   ├── trpc-session-packs-public.md
│   ├── booking-integration.md
│   └── http-routes-and-checkout.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 7 models, 5 enums, back-relations
└── migrations/
    ├── <ts>_add_session_packs/migration.sql        # tables + CHECK + partial unique index
    └── <ts>_seed_session_packs_feature/migration.sql

packages/types/
├── PackCheckoutService.d.ts                        # IPackCheckoutService (new)
└── Calendar.d.ts                                   # + CalendarEvent.sessionPack?

packages/lib/
├── dto/SessionPackDto.ts, PackPurchaseDto.ts, …    # DTOs + Zod schemas
├── errorCodes.ts                                   # + SessionPack* codes
└── session-packs/ISessionPackSessionReturner.ts    # interface/registry for app-store callers

packages/features/session-packs/
├── repositories/
│   ├── PrismaSessionPackRepository.ts              # packs + coverage
│   ├── PrismaPackPurchaseRepository.ts             # purchases + members + adjustments
│   ├── PrismaPackRedemptionRepository.ts           # tx-aware conditional updates
│   └── PrismaPackAuditRepository.ts                # append-only
├── services/
│   ├── SessionPackService.ts                       # CRUD, duplicate, archive, delete guard
│   ├── SessionPackCoverageService.ts               # search, approval state machine
│   ├── SessionPackPurchaseService.ts               # startCheckout, confirmCheckout, manual holder, close, adjust
│   ├── SessionPackAccessTokenService.ts            # HMAC token issue/verify
│   ├── SessionPackBookerService.ts                 # listForBooker
│   ├── SessionPackEligibilityService.ts            # FR-018 checks
│   ├── SessionPackRedemptionService.ts             # redeem/reserve/convert/carryOver/return
│   ├── SessionPackManageService.ts                 # manage-link operations, members
│   ├── SessionPackReminderService.ts               # running-low + expiring
│   ├── SessionPackAuditService.ts
│   └── SessionPackReconciliationService.ts         # invariant check (tests/admin)
├── lib/
│   ├── manageCode.ts                               # randomBytes + sha256
│   ├── usability.ts                                # pure predicates (coverage/purchase)
│   └── returnForBookings.ts                        # registers ISessionPackSessionReturner
├── di/ tokens.ts, *.module.ts, *.container.ts
└── **/*.test.ts, *.integration-test.ts

packages/features/bookings/lib/                     # touch points (see contracts/booking-integration.md)
├── bookingCreateBodySchema.ts                      # + sessionPackPurchaseUid, sessionPackToken
├── service/RegularBookingService.ts                # eligibility, skip payment, paid=true, webhook field
├── service/RecurringBookingService.ts              # reserve → convert → release
├── handleNewBooking/createBooking.ts               # redeem / carry-over inside saveBooking tx; paid inheritance rule
├── handleSeats/create/createNewSeat.ts             # per-seat redeem
├── handleSeats/cancel/cancelAttendeeSeat.ts        # per-seat return
├── handleSeats/reschedule/**                       # carry-over on seat moves
└── handleCancelBooking.ts                          # return

packages/trpc/server/routers/
├── viewer/sessionPacks/                            # authed router (contracts/trpc-session-packs-authed.md)
├── viewer/bookings/confirm.handler.ts              # return on reject
├── viewer/bookings/requestReschedule.handler.ts    # return on request reschedule
└── publicViewer/sessionPacks/                      # public procedures (contracts/trpc-session-packs-public.md)

packages/app-store/
├── _utils/payments/packCheckoutServices.ts         # hand-written adapter map
├── stripepayment/lib/PackCheckoutService.ts
├── paypal/lib/PackCheckoutService.ts               # + paypal/api/webhook.ts pack branch
└── mock-payment-app/lib/PackCheckoutService.ts

packages/emails/
├── session-pack-email-service.ts
├── templates/pack-{purchased,manage-link,running-low,expiring}-email.ts
└── src/templates/Pack*Email.tsx, BaseScheduledEmail.tsx (Paid with pack row)

packages/features/webhooks/lib/sendPayload.ts       # + sessionPackPurchaseUid?
packages/features/flags/config.ts                   # + "session-packs"

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/page.tsx
├── app/(use-page-wrapper)/packs/[id]/page.tsx
├── app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx
├── app/(booking-page-wrapper)/packs/m/[code]/page.tsx
├── app/api/session-packs/checkout/{return,cancel}/route.ts
├── app/api/cron/sessionPackReminders/route.ts
├── pages/api/trpc/sessionPacks/[trpc].ts
├── modules/session-packs/views/*.tsx, components/*.tsx, hooks/*.ts
├── modules/bookings/components/BookEventForm/*     # Your sessions panel, Book with pack
├── modules/users/views/users-public-view.tsx       # Packs tab
├── modules/shell/navigation/Navigation.tsx         # "session-packs" nav item
└── playwright/session-packs.e2e.ts

packages/features/bookings/Booker/store.ts          # sessionPack slice
packages/i18n/locales/en/common.json                # all new strings
.github/workflows/cron-sessionPackReminders.yml
```

**Structure Decision**: This uses the existing monorepo layout. Domain code goes in a new `packages/features/session-packs` slice. tRPC goes in `packages/trpc/server/routers/{viewer,publicViewer}/sessionPacks`. Provider adapters go in `packages/app-store/<app>/lib`. UI goes in `apps/web/modules/session-packs`, with App Router pages under the existing `(use-page-wrapper)` and `(booking-page-wrapper)` route groups. Booking-pipeline changes are narrow calls into the packs services at the touch points listed in [contracts/booking-integration.md](./contracts/booking-integration.md).

## Delivery slices (PR order)

Each slice is independently reviewable and stays behind the flag. Each is under 500 lines and 10 code files (generated Prisma types and locale JSON are excluded from the count).

1. **Schema**: models, enums, migrations (tables, CHECK, partial unique index, flag seed), `AppFlags`. *Needs reviewer sign-off on the schema (G15).*
2. **Core domain**: DTOs, error codes, repositories, `SessionPackService`, `SessionPackCoverageService`, DI, plus unit tests.
3. **Checkout**: `IPackCheckoutService`, mock, Stripe and PayPal adapters, adapter map, `SessionPackPurchaseService` (start, confirm, manual holder), return/cancel routes, plus tests.
4. **Host tRPC router and host UI part 1**: the `viewer.sessionPacks` pack and coverage procedures, the `/packs` list and edit pages, the nav item.
5. **Public sales page and profile tab**: the sales page, `startCheckout` / `purchaseStatus`, the profile tab, the "Pack purchased" email.
6. **Email proof and Booker panel**: the access-token service, `verifyEmail`, `listForBooker`, the Booker store slice, the Your sessions panel.
7. **Atomic redemption in booking creation**: the body schema, `RegularBookingService` / `createBooking` / seats integration, the webhook field, the confirmation and email "Paid with pack" block, plus booking-scenario and concurrency integration tests.
8. **Returns and carry-over**: cancel, reject, request reschedule, seat removal, seated and managed reschedules, the `paid` inheritance rule, reconciliation tests.
9. **Recurring**: reserve, convert, release, and the Booker occurrence cap.
10. **Holders, adjustments, close, refund flag**, plus the manage page (members, link replacement) and its tRPC procedures.
11. **Reminders**: running-low and expiring emails, the cron route and workflow, plus the E2E happy path.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change to `schema.prisma` and changes spanning several packages ("Ask first", G15) without a human to ask | The spec needs persistent packs, purchases and per-seat redemptions. The booking pipeline, emails, tRPC and app-store all have to take part | No storage-free design exists. Reusing `Payment`/`Booking.metadata` would break `Payment.bookingId NOT NULL` and could not enforce atomic or once-only bookkeeping (research R3, R6) |
| A separate `IPackCheckoutService` next to `IAbstractPaymentService` | Pack purchases have no booking, and every existing payment method and `Payment` row requires one | Making `Payment.bookingId` nullable touches every payment app, `handlePaymentSuccess` and the payment page, far outside the feature (research R3) |
| A dedicated `PackAuditEntry` table instead of `BookingAudit` | Most pack events (activation, member changes, link replacement) have no booking. Balance entries must be written in the same transaction as the balance change | `BookingAudit` is keyed by booking uid with a closed action set, and is written asynchronously by a tasker (research R15) |
| Raw SQL in the migration (CHECK constraint, partial unique index) | It is the database-level guarantee for SC-003 and SC-004 | Prisma schema syntax cannot express either. Relying only on application checks leaves no backstop |
