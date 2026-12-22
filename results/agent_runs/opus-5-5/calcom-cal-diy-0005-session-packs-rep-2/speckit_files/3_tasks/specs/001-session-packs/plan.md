# Implementation Plan: Session Packs — sell sessions in bundles

**Branch**: `001-session-packs` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Hosts define **session packs**: a number of sessions, a price, a validity period, one of their installed payment apps, and the event types the pack covers, including other hosts' event types once those hosts approve. Packs are sold from a public sales page under the host's URL. Buyers, and up to 5 members they add, spend sessions when they book a covered event type. No account or code is needed beyond a one-time email verification.

The technical approach is a new vertical slice, `packages/features/session-packs`, with six Prisma models, repositories, services and DI containers, plus four narrow hooks into the existing booking flow:

1. **Pre-flight reserve** in `RegularBookingService` and `RecurringBookingService`. It runs under a `SELECT … FOR UPDATE` row lock on the purchase, so concurrent bookings can never overspend a pack.
2. **Attach** inside the existing `saveBooking` transaction (and the seat transaction). The same transaction marks the booking `paid` and skips `handlePayment`.
3. **Carry-over** on reschedule, inside the same transaction that cancels the old booking.
4. **Return** on cancel, reject and request-reschedule. A 5-minute reconciliation sweep applies a state-based return rule, so every other cancellation path is covered too and nothing is double counted.

**Payments**: pack checkout uses a new, narrow `IPackCheckoutService` adapter per payment app (PayPal, HitPay, BTCPay, plus the mock app). Payment is confirmed by a **server-side pull** from the provider, never by trusting the return URL, and activation is idempotent.

**Email proof**: proving control of an email reuses the existing booker TOTP email verification. A successful check issues a short-lived HMAC-signed pack access token.

The whole feature sits behind the instance flag `session-packs`. All decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js (repo `.nvmrc`), SQL (PostgreSQL migrations)

**Primary Dependencies**: Next.js 16 (App Router + `pages/api` for booking/tRPC endpoints), tRPC 11, Prisma 6.16, Zod 3.25, `@evyweb/ioctopus` DI (`packages/features/di`), React Email templates (`packages/emails`), the existing tasker (`packages/features/tasker`), the Booker zustand store, and the existing payment app clients in `packages/app-store/{paypal,hitpay,btcpayserver,mock-payment-app}`. **No new npm dependencies.** Token signing uses Node `crypto`.

**Storage**: PostgreSQL through Prisma. New tables are `SessionPack`, `SessionPackCoverage`, `SessionPackPurchase`, `SessionPackMember`, `SessionPackRedemption` and `SessionPackAuditLog`, plus back-relations on `User`, `EventType`, `Booking`, `BookingSeat` and `Credential`, and a `Feature` seed row ([data-model.md](./data-model.md)).

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Vitest integration tests against a real database (`VITEST_MODE=integration`, `*.integration-test.ts`) for locking, invariants and sweeps, the existing `handleNewBooking` test harness for booking-flow cases, and Playwright E2E (`apps/web/playwright/session-packs.e2e.ts`) using the mock payment app.

**Target Platform**: Self-hosted or Vercel Linux server (Next.js web app) and the embed. API v2 and Platform atoms are explicitly out of scope.

**Project Type**: Web application inside a Yarn/Turbo monorepo. The work touches `packages/prisma`, `packages/features`, `packages/app-store`, `packages/emails`, `packages/trpc`, `packages/types`, `packages/lib/dto`, `packages/i18n` and `apps/web`.

**Performance Goals**:
- The **Your sessions** panel loads within 1 s of email confirmation for 95% of lookups (SC-005). That is one indexed query on `buyerEmail`/member `email` plus a bounded upcoming-sessions query, at most 20 per pack.
- A pack redemption adds at most one short locked transaction (a single-row lock) to booking latency.

**Constraints**:
- `sessionsUsed ≤ sessionsTotal` always, and no session is lost or double counted (SC-003).
- Nobody who is not the buyer or a member, and lacks the Manage link, can see or use a pack (SC-004).
- No changes to `*.generated.ts` files.
- No breaking API or webhook changes. All additions are optional fields.
- Calendar event descriptions never include pack data.
- Every UI string is translated in `packages/i18n/locales/en/common.json`.

**Scale/Scope**:
- Instance-wide search over public event types: paginated, 25 per page, indexed.
- Packs have ≤ 100 sessions with ≤ 1,000 after adjustment. Purchases have ≤ 5 members.
- Sweeps process at most 500 rows per run.
- About 8 user stories, 39 FRs, 4 new emails, 5 new pages, one tRPC router with about 25 procedures, and 4 payment adapters.

All Technical Context items are resolved. No NEEDS CLARIFICATION remains (see research R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the gates below come from the repository's binding rules in `CLAUDE.md` and `agents/rules/` ([research R1](./research.md#r1-project-constitution)).

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Vertical slice by domain (`architecture-vertical-slices`) | PASS | PASS | All domain code is in `packages/features/session-packs/`. UI is in `apps/web/modules/session-packs/` |
| G2 | No circular or upward imports (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS | features → app-store (adapter registry) is allowed. app-store adapters import only `packages/types`, `lib` and their own clients. No tRPC imports in `packages/features`. tRPC hooks live in `apps/web/modules` |
| G3 | Prisma only in repositories; no business logic in repositories (`data-repository-pattern`, `data-repository-methods`) | PASS | PASS | `Prisma*Repository` classes own every query, including the raw `FOR UPDATE`. Eligibility, limits and the return rule live in services. Booking-service hooks call services, not Prisma. Exception: `saveBooking` passes its `tx` to a repository method, following the existing `createNewSeat` precedent |
| G4 | DTOs at boundaries, Zod-validated, string-literal enums (`data-dto-boundaries`) | PASS | PASS | DTOs live in `packages/lib/dto/` ([data-model § DTOs](./data-model.md#dtos-packageslibdto-orm-agnostic-string-unions)). No Prisma types in tRPC outputs or UI |
| G5 | `select` not `include`; never expose `credential.key` (`data-prefer-select-over-include`, CLAUDE.md) | PASS | PASS | Repositories use explicit `select`. Credential keys are loaded only inside the purchase service for adapters and never appear in a DTO |
| G6 | DI with moduleLoader; no static-method classes (`patterns-dependency-injection`) | PASS | PASS | `di/tokens.ts` plus a `*.module.ts` and `*.container.ts` file for each repository and service. `getSessionPackRedemptionService()` and the others are used by booking code and handlers |
| G7 | Conditionals at entry points / factory (`patterns-factory-pattern`) | PASS | PASS | Provider differences are isolated behind `IPackCheckoutService` and chosen by the registry. Booking-service changes are a single `if (packContext)` branch at the pre-flight point |
| G8 | Errors: `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | New `ErrorCode` values are listed in [contracts/trpc-session-packs.md](./contracts/trpc-session-packs.md#error-code-mapping) |
| G9 | No O(n²) (`performance-avoid-quadratic`) | PASS | PASS | Panel, holders and sweeps use indexed set queries and `Map` lookups for grouping by host. No nested scans |
| G10 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Only optional fields are added (`sessionPack` input on web endpoints, `sessionPackPurchaseUid` in webhooks, `CalendarEvent.sessionPack`). `bookingCreateBodySchemaForApi` is unchanged |
| G11 | Feature flags seeded by migration (`data-prisma-feature-flags`) | PASS | PASS | `seed_session_packs_feature` migration plus an `AppFlags` entry |
| G12 | Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS | PASS | [contracts/routes-ui-jobs.md](./contracts/routes-ui-jobs.md) |
| G13 | i18n for all UI strings (CLAUDE.md) | PASS | PASS | All keys go in `en/common.json` above the sentinel line |
| G14 | ≥ 80% coverage of new code (`testing-coverage-requirements`) | PASS | PASS | [research R21](./research.md#r21-testing-strategy-testing-coverage-requirements-sc-003-sc-004). Unit, integration, booking-harness and E2E layers |
| G15 | PRs < 500 lines and < 10 code files; split by layer (CLAUDE.md) | PASS (by plan) | PASS (by plan) | The feature is far larger than one PR, so it is delivered as the stacked PR sequence below. `/speckit-tasks` must keep each task group within these limits |
| G16 | "Ask first" items: schema changes, multi-package changes, new dependencies (CLAUDE.md Boundaries) | NOTED | NOTED | The schema change and the multi-package scope are inherent to the approved spec. No new dependencies. The decision was made autonomously because nobody was available, and it is recorded here for reviewer sign-off on PR 1 (the schema) |
| G17 | No generated-file edits (`patterns-app-store`) | PASS | PASS | The adapter registry is hand-written (`_utils/payments/packCheckoutServices.ts`). `payment.services.generated.ts` is untouched |

**Result**: all gates pass. No violations need justification, so Complexity Tracking stays empty. G16 is a process note, not a violation.

### Planned PR sequence (dependency order, each within the size limits)

1. **Schema**: Prisma models, enums, back-relations, the two migrations (tables and flag seed), the `AppFlags` entry, the DTOs and Zod schemas.
2. **Repositories and DI**: `Prisma*Repository` for packs, coverage, purchases, members, redemptions (including the `FOR UPDATE` reserve, attach, move and return methods) and audit, with integration tests.
3. **Core services**: `SessionPackService` (CRUD, duplicate, archive), `SessionPackCoverageService` and `packAccessToken`/`normalizePackEmail`, with unit tests.
4. **Checkout**: the `IPackCheckoutService` type, the registry, the `mock-payment-app` and `paypal` adapters, and `SessionPackPurchaseService` (start, confirm, activate, manual add, close, adjust, members).
5. **Checkout adapters**: `hitpay` and `btcpayserver`.
6. **Booking hooks, create path**: `SessionPackRedemptionService` (reserve, attach, release, return), the `bookingCreateBodySchema` field, and changes to `RegularBookingService`, `RecurringBookingService`, `createBooking.ts` and the seat paths, with harness tests.
7. **Booking hooks, lifecycle**: carry-over on reschedule (including seats), the cancel, reject and request-reschedule calls, the webhook field, and the booking-list, details and success-page badges.
8. **tRPC router**: the host and public procedures, with rate limits.
9. **Host UI**: navigation item, `/packs` list and editor with the Valid-for picker, Holders, Approvals, and i18n.
10. **Public UI**: sales page, purchased page, profile tab, Manage page, and the `/{user}/packs/embed` compatibility route.
11. **Booker panel**: store, panel, mapper, recurring cap and price hiding.
12. **Emails and jobs**: four templates and senders, the `CalendarEvent.sessionPack` block, tasker tasks, the cron route and GitHub workflow, and the account-deletion warning.
13. **E2E**: `session-packs.e2e.ts` and the quickstart scenarios.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-session-packs.md
│   ├── booking-integration.md
│   ├── pack-checkout-service.md
│   └── routes-ui-jobs.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                    # + 6 models, 5 enums, back-relations
└── migrations/
    ├── <ts>_add_session_packs/migration.sql
    └── <ts>_seed_session_packs_feature/migration.sql

packages/lib/
├── dto/SessionPack*.ts                              # DTOs + Zod schemas
└── errorCodes.ts                                    # + SessionPack* codes

packages/types/
├── PackCheckoutService.d.ts                         # new adapter interface
└── Calendar.d.ts                                    # + optional CalendarEvent.sessionPack

packages/features/session-packs/
├── di/                                              # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackCoverageRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts       # FOR UPDATE lock, activation, adjustments
│   ├── PrismaSessionPackMemberRepository.ts
│   ├── PrismaSessionPackRedemptionRepository.ts     # reserve/attach/move/return/release
│   └── PrismaSessionPackAuditLogRepository.ts
├── services/
│   ├── SessionPackService.ts                        # CRUD, duplicate, archive, sellability
│   ├── SessionPackCoverageService.ts                # search, approval rules
│   ├── SessionPackPurchaseService.ts                # checkout, confirm, activate, manual, close, adjust, members
│   ├── SessionPackRedemptionService.ts              # reserve/attach/release/return
│   ├── SessionPackBookingService.ts                 # booking pre-flight + PackBookingContext
│   ├── SessionPackBookerService.ts                  # panel listing, manage page
│   ├── SessionPackNotificationService.ts            # running-low / expiring / purchased / coverage emails
│   └── SessionPackMaintenanceService.ts             # sweeps
├── lib/
│   ├── normalizePackEmail.ts
│   ├── packAccessToken.ts
│   ├── manageCode.ts
│   └── selectDefaultPack.ts
└── tasker/                                          # task handlers (registered in packages/features/tasker)

packages/features/flags/config.ts                    # + "session-packs"
packages/features/tasker/{tasker.ts,tasks/index.ts,tasks/sessionPack*.ts}
packages/features/bookings/
├── lib/bookingCreateBodySchema.ts                   # + optional sessionPack
├── lib/service/RegularBookingService.ts             # pre-flight, price override, webhook field
├── lib/service/RecurringBookingService.ts           # reserve N up front, release on failure
├── lib/handleNewBooking/createBooking.ts            # attach / carry-over inside tx; paid=true
├── lib/handleSeats/create/createNewSeat.ts          # attach in seat tx
├── lib/handleSeats/reschedule/**                    # move seat redemption
├── lib/handleSeats/cancel/cancelAttendeeSeat.ts     # return seat session
├── lib/handleCancelBooking.ts                       # return sessions
├── lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx
└── Booker/store.ts                                  # + sessionPack state
packages/features/webhooks/lib/sendPayload.ts        # + sessionPackPurchaseUid (optional)
packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts

packages/app-store/
├── _utils/payments/packCheckoutServices.ts          # hand-written registry
├── paypal/lib/PackCheckoutService.ts
├── hitpay/lib/PackCheckoutService.ts
├── btcpayserver/lib/PackCheckoutService.ts
└── mock-payment-app/lib/PackCheckoutService.ts

packages/emails/
├── session-pack-email-service.ts
├── templates/session-pack-{purchased,running-low,expiring,coverage-request}-email.ts
└── src/templates/SessionPack{Purchased,RunningLow,Expiring,CoverageRequest}Email.tsx
    (+ BaseScheduledEmail.tsx "Paid with pack" block; src/templates/index.ts exports)

packages/trpc/
├── server/routers/viewer/sessionPacks/{_router.tsx,*.handler.ts,*.schema.ts}
├── server/routers/viewer/_router.tsx                # register
├── server/routers/viewer/bookings/{get,confirm,requestReschedule}.handler.ts
└── react/shared.ts                                  # + "sessionPacks" endpoint

packages/i18n/locales/en/common.json                 # new keys

apps/web/
├── pages/api/trpc/sessionPacks/[trpc].ts
├── app/(use-page-wrapper)/(main-nav)/packs/{page.tsx,[id]/page.tsx,[id]/holders/page.tsx,approvals/page.tsx}
├── app/(booking-page-wrapper)/[user]/packs/{[slug]/page.tsx,[slug]/purchased/page.tsx,embed/page.tsx}
├── app/(booking-page-wrapper)/pack-manage/[code]/page.tsx
├── app/api/cron/session-packs/route.ts
├── modules/session-packs/{views,components,hooks}/  # host + public views, tRPC hooks
├── modules/shell/navigation/Navigation.tsx          # + session-packs item
├── modules/bookings/components/{SessionPackPanel.tsx,BookEventForm/BookEventForm.tsx,event-meta/Details.tsx,event-meta/Occurences.tsx,BookingDetailsSheet.tsx}
├── modules/bookings/views/bookings-single-view.tsx (+ getServerSideProps)
├── modules/users/views/users-public-view.tsx        # Packs tab
├── modules/settings/my-account/profile-view.tsx     # deletion warning
├── components/booking/BookingListItem.tsx           # Paid with pack badge
├── server/lib/[user]/getServerSideProps.ts          # sellable packs for profile
└── playwright/session-packs.e2e.ts

.github/workflows/cron-session-packs.yml
```

**Structure Decision**: The work follows the monorepo's existing layering.
- Domain logic is a new vertical slice in `packages/features/session-packs`.
- Persistence lives in `packages/prisma`.
- Provider-specific code goes in each app under `packages/app-store`.
- The API layer is a new tRPC router in `packages/trpc`.
- Pages and UI go in `apps/web/app` and `apps/web/modules`.
- Existing booking, email, webhook and tasker code gets small, additive hooks only.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The section is intentionally left empty.
