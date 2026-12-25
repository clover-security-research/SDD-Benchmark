# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts sell bundles of sessions; clients spend them when booking, without an account or a pack code.

The feature is a new slice, `packages/features/session-packs`, connected to the booking flow at a few explicit points:

- **Spending** happens inside the database transaction that creates the booking, using a conditional decrement, so a pack cannot be overspent and a failed booking costs nothing.
- **Returning and moving** sessions are separate, explicit operations. Rescheduling also marks a booking as cancelled, so reacting to status alone would hand out free sessions.
- **Proof of email** is a revocable server-side record behind a browser cookie, checked on every lookup and booking.
- **Payment** uses small per-app checkout adapters, because existing payment records require a booking.

## Needs attention

1. **Stripe does not work in this repository today.** Its payment webhook always returns 404 and its payment form was removed. This plan adds Stripe for packs only. Ordinary paid bookings through Stripe stay broken, so a client who unticks a pack on a Stripe-priced event type still cannot pay. Confirm which providers the design partners use.
2. **The schema change needs approval** under the repository's "ask first" rule: ten new tables, no changes to existing columns. Nobody was available to ask.
3. **The existing rate limiter does nothing without Unkey**, so packs use a small database-backed one.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository

**Primary Dependencies**: Next.js 16, React, tRPC, Prisma 6.16, Zod, `@evyweb/ioctopus`, NextAuth, Stripe SDK. No new dependencies.

**Storage**: PostgreSQL through Prisma

**Testing**: Vitest (unit, and integration against PostgreSQL), Playwright

**Target Platform**: Web app and embed; API v2 only for returning and carrying over sessions

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Pack panel within 1 second of finishing typing in 95% of cases (SC-008): 300 ms debounce and one indexed query

**Constraints**: No overspending under 50 simultaneous bookings; identical responses for unproven emails; behaviour of bookings without packs unchanged

**Scale/Scope**: 48 functional requirements, 10 new tables, 2 tRPC routers, 5 payment adapters, about 15 places in existing booking code

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template. As the spec states, the repository's engineering rules (`CLAUDE.md`, `agents/rules/`) are used as gates.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; features do not import tRPC | Pass | Pass |
| Prisma only in repositories; services through DI | Pass | Pass, with exception 1 |
| No imports from features in app-store | Pass | **Exception 2** |
| DTOs at boundaries, `select` not `include` | Pass | Pass |
| `ErrorWithCode` outside tRPC | Pass | Pass |
| No breaking API changes | Pass | Pass: only optional fields added |
| No quadratic work | Pass | Pass |
| 80% test coverage of new code | Pass | Pass: see [quickstart.md](quickstart.md) |
| PRs under 500 lines and 10 files | At risk | Pass with the split below |
| Ask before schema or multi-package changes | Needs approval | Needs approval before PR 1 merges |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── booking-lifecycle.md   # Hooks into booking, cancelling, rescheduling
│   ├── trpc.md
│   └── http.md                # Pages, payment, webhooks, cron, emails
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/                              # tables; feature flag; GA enable
packages/features/session-packs/
├── di/
├── repositories/                            # Pack, Purchase, Redemption, Access, RateLimit
├── services/
│   ├── SessionPackService.ts                # definitions, coverage, approvals
│   ├── PackPurchaseService.ts               # checkout, confirmation, holders
│   ├── PackRedemptionService.ts             # claims, holds, release, carry-over
│   ├── PackAccessService.ts                 # codes, links, proof, members
│   ├── PackMaintenanceService.ts            # scheduled job
│   └── PackNotificationService.ts
└── lib/                                     # tokens, cookie, validation
packages/features/bookings/                  # hooks listed in booking-lifecycle.md
packages/app-store/
├── _utils/payments/                         # adapter map, pack confirmation entry point
└── {stripepayment,paypal,hitpay,btcpayserver,alby}/lib/PackCheckoutService.ts
packages/trpc/server/routers/viewer/{sessionPacks,sessionPacksPublic}/
packages/emails/{templates,src/templates}/
packages/lib/dto/
packages/i18n/locales/en/common.json
apps/web/
├── app/(use-page-wrapper)/session-packs/          # host and Manage pack pages
├── app/(booking-page-wrapper)/[user]/packs/       # sales page and embed guard
├── app/session-packs/open/[token]/route.ts
├── app/api/cron/session-packs/route.ts
├── modules/session-packs/                         # views, hooks, Booker panel
├── pages/api/book/                                # accept packPurchaseUid
├── pages/api/integrations/{stripepayment/webhook,paypal/pack-capture}.ts
└── playwright/session-packs.e2e.ts
apps/api/v2/src/lib/services/                      # DI wiring only
```

**Structure Decision**: Business rules stay in `packages/features/session-packs`; anything using tRPC is in `apps/web/modules/session-packs`. The Booker is shared with Platform components, so the panel is passed in by `BookerWebWrapper` and Platform is unaffected.

## Key flows

**Booking**: endpoint reads `packPurchaseUid`, cookie and session → resolver returns a claim → existing checks run with price 0 → one transaction creates the booking and takes the session → emails and webhooks follow.

**Purchase**: sales page → pending purchase with terms fixed → provider checkout → verified confirmation → conditional activation → email.

**Access**: link, code or verified sign-in → proof for that browser and email → each request checks proof *and* that the email is the buyer or a current member.

## Booker behaviour

- The panel appears after a valid email is typed. Unproven emails see only the constant option.
- Selecting a pack hides price and changes the button to "Book with pack"; the "Pay and book" path returns when unticked.
- Changing the email clears the selection.
- A series larger than the balance prompts the client to reduce it to the maximum available.
- When rescheduling a booking whose session will carry over, no panel is shown and the form says it stays on the pack. After Request reschedule, the panel appears as for a new booking.
- A failed or rate-limited lookup hides the panel and never blocks normal booking.

## Delivery

Each PR is a draft, stays within size limits (generated files and lock files excluded), and is safe to merge with the switch off.

| PR | Content | Stories |
|---|---|---|
| 1 | Schema, migration, feature flag | All |
| 2 | Pack repositories, service, coverage rules, DI | US1, US5 |
| 3 | Redemption service with concurrency tests | US3 |
| 4 | Access service: codes, links, proof, rate limits | US2, US6 |
| 5 | Purchase service, Stripe adapter and webhook | US1 |
| 6 | PayPal, HitPay, BTCPay and Alby adapters | US1 |
| 7 | Return sessions on cancel, reject and Request reschedule | US4 |
| 8 | Spend and carry over in `RegularBookingService`, API v2 wiring | US2–US4 |
| 9 | Seats | US2, US4 |
| 10 | Series | US7 |
| 11 | tRPC routers | All |
| 12 | Host pages: packs, holders, approvals, navigation | US1, US5, US8 |
| 13 | Sales page, profile tab, checkout status | US1 |
| 14 | Booker panel and booking page | US2 |
| 15 | Manage pack and members | US6 |
| 16 | Emails, webhook field, scheduled job | US1, US8 |
| 17 | Bookings list label, account deletion warning, metrics | US5, US8 |
| 18 | End-to-end tests; later, the GA switch-on migration | All |

PRs 7 and 8 must both be live before the switch is turned on anywhere: spending without returns would cost clients sessions. PRs that outgrow the limits, most likely 11 and 12, are split further in `tasks.md`.

**Beta (2027-02-22)** needs PRs 1–18 without the GA migration. If the date is at risk, PR 6 can be reduced to the providers the design partners use, since the pack form offers only apps with an adapter. **GA (2027-04-12)** enables the switch by default.

## Risks

| Risk | Mitigation |
|---|---|
| A cancellation path is missed | Listed in one contract, tested one by one; reconciliation corrects and logs |
| Changes disturb ordinary bookings | Hooks do nothing without a claim; existing test assertions must pass unmodified |
| Browsers block cookies in embeds | Partitioned cookie, code fallback, normal booking always available |
| Lost webhooks delay activation | Providers retry on 5xx; the status screen says payment is being confirmed; the owner can add the holder manually |
| Encryption key rotation breaks links | Documented; owners can resend links |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 1. Booking code passes its Prisma transaction to the pack service | Creating the booking and taking the session must succeed or fail together | Separate transactions need holds and cleanup for every booking, and allow a paid booking with no session |
| 2. `packages/app-store` calls `packages/features/session-packs` | Provider webhooks and two connected apps live there. `handlePaymentSuccess` and these same files already import from features. | New webhook routes would require hosts to reconnect PayPal, Alby and BTCPay |
| Own rate limiter | The shared one is inactive without Unkey | FR-017 would not hold on self-hosted instances |
| Own email codes | Existing codes have no attempt limit | FR-017 requires stopping after 5 wrong attempts |
