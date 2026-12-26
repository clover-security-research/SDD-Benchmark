# Implementation Plan: Session Packs — sell sessions in bundles

**Branch**: `001-session-packs` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A host defines a pack (sessions, price, validity, covered event types), sells it from a public page through a payment app they have connected, and clients spend sessions from it when they book.

Technical approach, in one paragraph: a new vertical slice `packages/features/session-packs` owns nine new tables. A session is taken by a single conditional `UPDATE` executed **inside the existing booking transaction**, backed by a database `CHECK`, so a booking and its session commit together and a purchase can never be oversold. Sessions are returned by one idempotent function that every cancel/reject/reschedule route calls and that a reconciler also runs before every balance read. A pack may be shown or spent only for an email the server has seen proof for (signed-in verified email, a one-time code remembered per browser for 90 days, or the manage link), and that proof is resolved on the server, never taken from the request body. Purchases are activated only by a provider-verified payment of the exact amount, through an optional capability that payment apps implement; `Payment` and existing booking payment code are not changed.

**Findings that shape scope** (details in [research.md](./research.md); each needs a product owner's eye):

1. **Stripe cannot be offered for packs in v1.** In this edition the Stripe payment webhook is a 404 stub, so there is no provider confirmation to activate a purchase on. v1 supports PayPal and HitPay for beta, Alby and BTCPay Server before GA, and the mock payment app for tests (R10).
2. **Team event types are not selectable in "Valid for" in v1**; personal, publicly listed event types only (R12).
3. **Embedded Booker**: the 90-day "remembered on this browser" proof works per embedding site in most browsers and degrades to "confirm once per visit" where third-party cookies are blocked (R8).
4. **A payment that arrives after the 24-hour lapse does not activate the purchase**; it is recorded for the owner (R11).
5. **Rate limiting is a no-op on instances without `UNKEY_ROOT_KEY`.** The security-critical controls in this plan do not depend on it; flood controls do (R8, contracts/http-routes.md).
6. A latent free-session path in existing reschedule behaviour (`paid` inherited from the original booking) is closed by an explicit guard (R7).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js as pinned by the repository

**Primary Dependencies**: Next.js 16 (App Router pages, Pages Router API routes for booking and payment webhooks), React 18, tRPC 11, Prisma 6.16, Zod 3, NextAuth, `@evyweb/ioctopus` DI via the repository's `moduleLoader` pattern, Tailwind, `@calcom/ui`, `@calcom/emails`, internal tasker (`packages/features/tasker`). **No new dependencies.**

**Storage**: PostgreSQL through Prisma. Nine new tables, two additive migrations (tables; feature-flag seed). One raw SQL statement (conditional counter update) confined to a repository. No change to existing columns.

**Testing**: Vitest unit tests beside the code (`TZ=UTC yarn test`); `*.integration-test.ts` against PostgreSQL (`VITEST_MODE=integration`) for concurrency and accounting invariants; Playwright E2E (`yarn e2e`) with the mock payment app. Target ≥ 80% coverage of new code per `agents/rules/testing-coverage-requirements.md`.

**Target Platform**: Self-hosted Cal.diy web application (`apps/web`) on Linux/Node or Vercel; evergreen browsers, including the embedded Booker in a third-party iframe.

**Project Type**: Web application in a Yarn/Turbo monorepo (feature package + tRPC API + Next.js UI).

**Performance Goals**: Pack booking adds at most two indexed statements to the existing booking transaction and no extra network call before commit (SC-007, FR-029). The Booker panel query returns in under 500 ms server-side at p95 so the balance is visible within 2 s. No O(n²) work: coverage and holder checks are indexed lookups; holder lists are paginated.

**Constraints**: Sessions in use never exceed total and never go below zero under any concurrency (FR-026). A session is returned at most once (FR-035). Responses are identical for unproven emails whether or not they hold a pack (FR-019). Activation only on provider-verified exact amount, idempotent (FR-012). Emails, audit entries and metrics never delay or fail a booking (FR-029). Existing bookings, payments and event types are unaffected (FR-054). Layering rules: `features` must not import `trpc`; `app-store` must not import `features`.

**Scale/Scope**: Instance-wide feature behind the `session-packs` switch. Expected order of magnitude per instance: thousands of packs, tens of thousands of purchases, hundreds of thousands of redemptions. About 8 screens (packs list, pack editor, holders, requests, sales page, checkout/confirmation, manage, Booker panel), 6 email templates, ~30 tRPC procedures, 4 route handlers. Out of scope: API v2, Platform atoms, subscriptions, provider refunds, new webhook triggers.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding rules instead (`CLAUDE.md`, `agents/rules/`). Filling in the constitution is a separate step (`/speckit-constitution`) and was not done here.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Vertical slice; `features` does not import `trpc`; `app-store` does not import `features`; tRPC hooks live in `apps/web/modules` (`architecture-*`) | PASS | PASS — slice in `packages/features/session-packs`; payment webhooks reach it through a hook registered by `apps/web` (contracts/payment-provider.md) |
| G2 | Database access only in repositories, `select` not `include`, no business logic in repositories, never expose `credential.key` (`data-*`) | PASS | PASS — seven `Prisma*Repository` classes; the raw conditional update is data access with no decision logic; credential keys are passed to payment services server-side only and appear in no DTO |
| G3 | DTOs at boundaries, in `packages/lib/dto`, string-literal unions, Zod-validated (`data-dto-boundaries`) | PASS | PASS — DTO list in data-model.md |
| G4 | Dependency injection via `moduleLoader`; no static service classes (`patterns-dependency-injection`) | PASS | PASS — `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service |
| G5 | Conditionals at entry points, not scattered (`patterns-factory-pattern`) | PASS | PASS with note — one authorisation call at the top of booking creation turns a pack booking into the existing "free event type" path; the transaction receives an optional pack step. Cancel routes get one uniform call each |
| G6 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS |
| G7 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS — one optional request field, optional response fields, optional webhook field; API v1/v2 untouched |
| G8 | Avoid O(n²); Day.js only where timezone-aware (`performance-*`) | PASS | PASS — date arithmetic for expiry uses native `Date`/`date-fns` |
| G9 | ≥ 80% coverage of new code; type-check and Biome before push (`testing-*`, `ci-*`) | PASS | PASS — test layers defined above and in quickstart.md |
| G10 | PRs < 500 lines and < 10 code files, draft, conventional commits (`quality-pr-creation`) | PASS | PASS — delivery slices below |
| G11 | All UI strings through `t()` and `common.json`; permission checks in `page.tsx` | PASS | PASS |
| G12 | Feature flag seeded by migration (`data-prisma-feature-flags`) | PASS | PASS |
| G13 | **Ask first**: schema changes, changes across packages, new dependencies (`CLAUDE.md` Boundaries) | **NOTED** | **NOTED** — see Complexity Tracking. No new dependency. Schema change and multi-package change are inherent to the feature; nobody was available to ask, so the schema is isolated in the first PR for explicit review |

No unjustified violation. Result: **PASS**, with G13 recorded.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc.md
│   ├── http-routes.md
│   ├── booking-request.md
│   ├── payment-provider.md
│   └── emails.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 9 models, 7 enums (data-model.md)
└── migrations/
    ├── <ts>_add_session_packs_tables/
    └── <ts>_seed_session_packs_feature/

packages/lib/dto/                                   # Pack*, PackPurchase*, PackRedemption*, PackCoverageRequest DTOs + Zod schemas

packages/types/PaymentService.d.ts                  # + optional IPackPaymentCapable
packages/types/Calendar.d.ts                        # + CalendarEvent.packPayment

packages/features/session-packs/                    # NEW vertical slice
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaPackRepository.ts
│   ├── PrismaPackCoverageRepository.ts
│   ├── PrismaPackPurchaseRepository.ts             # conditional take / release statements
│   ├── PrismaPackRedemptionRepository.ts
│   ├── PrismaPackPaymentRepository.ts
│   ├── PrismaPackAuditRepository.ts
│   └── PrismaPackEmailProofRepository.ts           # challenges + proofs
├── services/
│   ├── PackService.ts                              # CRUD, archive, sellable rules
│   ├── PackCoverageService.ts                      # search, request, approve/decline/withdraw
│   ├── PackCheckoutService.ts                      # start checkout, limits, snapshot
│   ├── PackPurchaseService.ts                      # activateFromProvider, manual holder, close, adjust, lapse
│   ├── PackSessionService.ts                       # take, reserve/claim, carryOver, releaseForBookings, settle
│   ├── PackBookingAuthorizer.ts                    # FR-024 decision
│   ├── PackEmailProofService.ts                    # challenge, confirm, resolve proven emails
│   ├── PackManageService.ts                        # manage token, members, re-send, replace
│   ├── PackEmailContextService.ts                  # per-recipient email block
│   └── PackMetricsService.ts
├── lib/                                            # normalizeEmail, tokens, feature-switch guard, constants
├── tasker/                                         # packAudit, sendPackEmail task handlers
└── **/*.test.ts, **/*.integration-test.ts

packages/features/flags/config.ts                   # + "session-packs"
packages/features/tasker/                           # register the two task types

packages/features/bookings/                         # touched, not restructured
├── lib/bookingCreateBodySchema.ts                  # + packPurchaseUid
├── lib/dto/types.ts                                # + bookingMeta.provenEmails
├── lib/service/RegularBookingService.ts            # authorise; price → 0; paid-inheritance guard
├── lib/service/RecurringBookingService.ts          # reserve N / release unclaimed
├── lib/handleNewBooking/createBooking.ts           # pack step inside the transaction (take / claim / carry-over)
├── lib/handleSeats/**                              # seat take, seat release, seat reschedule
├── lib/handleCancelBooking.ts                      # releaseForBookings
└── (credentials/handleDeleteCredential.ts, BookingRepository reassignment cancel)

packages/app-store/
├── _utils/payments/packPaymentHook.ts              # NEW seam (no features import)
├── mock-payment-app/lib/PaymentService.ts          # + IPackPaymentCapable
├── paypal/{lib/PaymentService.ts,api/webhook.ts,api/capture.ts}
├── hitpay/{lib/PaymentService.ts,api/webhook.ts}
└── alby/, btcpayserver/                            # before GA

packages/emails/
├── templates/ + src/templates/                     # 5 new templates; pack block in BaseScheduledEmail
└── session-packs-email-service.ts

packages/trpc/server/routers/
├── viewer/sessionPacks/                            # owner, holders, coverage (authed)
├── viewer/admin/                                   # + sessionPacks.metrics
├── viewer/bookings/{confirm,requestReschedule}.handler.ts   # releaseForBookings
└── publicViewer/sessionPacks/                      # sales page, checkout, proof request, forBooker, manage

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/        # list, [id], [id]/holders, requests
├── app/(booking-page-wrapper)/[user]/packs/[slug]/ # sales page
├── app/(booking-page-wrapper)/pack-checkout/[paymentUid]/
├── app/(booking-page-wrapper)/pack/[token]/        # manage
├── app/api/session-packs/                          # email-proof, manage/[token]/book
├── app/api/cron/session-packs/route.ts
├── pages/api/book/{event,recurring-event}.ts       # resolve provenEmails into bookingMeta
├── pages/api/integrations/*/webhook.ts             # register pack payment hook
├── modules/session-packs/                          # views, components, hooks (tRPC)
├── modules/bookings/components/                    # YourSessionsPanel, confirm-email step, Book with pack
├── modules/users/views/users-public-view.tsx       # Packs tab
├── modules/shell/navigation/Navigation.tsx         # Packs item
├── components/booking/BookingListItem.tsx          # "Paid with pack"
├── playwright/session-packs.e2e.ts
└── vercel.json                                     # cron entry

packages/features/bookings/Booker/store.ts          # selected pack, proof state
packages/i18n/locales/en/common.json                # all new strings
```

**Structure Decision**: Follow the repository's vertical-slice layout. All pack rules live in the new `packages/features/session-packs` slice behind DI containers; other packages are touched only at the seams listed above (booking transaction, cancel routes, payment webhooks, emails, UI). Nothing is restructured.

### Delivery slices

Each slice is one or more draft PRs within the repository's size limit, mergeable on its own with the switch off. Order follows dependencies; the mapping to user stories is for `/speckit-tasks`.

| # | Slice | Contains | Stories |
|---|---|---|---|
| 1 | Schema + flag | Prisma models, migrations, flag seed, `AppFlags` entry | all |
| 2 | Slice skeleton | DTOs, repositories, DI wiring, `PackSessionService` (take/reserve/claim/carry/release/settle) with integration tests for the invariants | all |
| 3 | Pack management | `PackService`, owner tRPC procedures, `/packs` list + editor (own event types only), navigation | US1 |
| 4 | Payment capability | `IPackPaymentCapable`, hook seam, mock payment app, `PackCheckoutService`, `PackPurchaseService.activateFromProvider`, lapse | US1 |
| 5 | Sales + checkout UI | sales page, profile tab, checkout/confirmation page, **Pack purchased** email | US1 |
| 6 | Email proof | challenge/proof tables in use, route handlers, `provenEmails` in booking routes | US2 |
| 7 | Book with a pack | authoriser, transaction step, paid-inheritance guard, response fields, Booker panel, bookings list label, booking email block | US2 |
| 8 | Returns | `releaseForBookings` at every route in R6, reschedule carry-over, cron reconciler | US2, US3 |
| 9 | Manage + members | manage token, manage page, members, re-send, "Book with this pack" | US5 |
| 10 | Coverage consent | search, request/approve/decline/withdraw, Requests page, request email, grouped sales page | US4 |
| 11 | Holders admin | holders list, manual holder, close, adjust, replace link, audit view | US6 |
| 12 | Recurring + seats | reservation flow, seat redemptions, seat cancel/reschedule | US7 |
| 13 | Reminders + metrics | running-low, expiring, admin metrics | US8 |
| 14 | Real providers | PayPal, HitPay (beta); Alby, BTCPay Server (GA) | US1 |
| 15 | E2E + hardening | Playwright suite, embed check, security test cases from quickstart.md | all |

Beta (2027-02-22) needs slices 1–11 and 14 (PayPal, HitPay); slices 12–13 and the remaining providers land before GA (2027-04-12).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G13: schema change and changes across several packages without prior sign-off | The feature is new persistent data (packs, purchases, session ledger) and must act inside booking creation, cancellation, payments and emails, which live in different packages | Storing packs in existing JSON metadata columns avoids a migration but cannot give atomic counting, uniqueness or `CHECK` guarantees (FR-026) and would put pay-relevant state in client-writable booking metadata (FR-027) |
| One raw SQL statement in a repository | `sessionsUsed + n <= sessionsTotal` in a conditional `UPDATE … RETURNING` is the oversell guard; Prisma's query API cannot express it for n > 1 | Row lock + read + write in application code needs explicit locking and retries and is easier to get wrong; a field-reference `updateMany` only works for n = 1 |
| Nine new tables | Each maps to a spec entity or a security control (email challenge, remembered proof, pack payment) | Re-using `Payment` (non-null `bookingId`), `VerificationToken` (no attempt counter) or `BookingAudit` (requires a booking) would change existing tables' meaning, contrary to FR-054 |
| Returns handled both by explicit calls and by a reconciler | Booking status is written in ten places with no shared cancel service, two of them in `app-store`, which cannot import the feature | Call sites alone cannot satisfy "any other route" (FR-033); a reconciler alone would delay explicit returns and lose the acting user for the audit entry |
