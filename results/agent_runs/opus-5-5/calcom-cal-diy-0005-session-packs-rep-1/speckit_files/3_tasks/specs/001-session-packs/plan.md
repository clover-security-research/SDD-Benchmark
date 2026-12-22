# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Hosts define **session packs**: a number of sessions, a price, a validity period, a payment app and the event types the pack covers. They sell packs from a public sales page through a payment app they already have installed, and the money goes to the host's own payment account. Clients spend sessions when booking. They prove control of their email once per browser session; no account or pack code is needed. A session is reserved atomically as part of accepting the booking, moved on reschedule, and returned exactly once on every cancellation path.

The technical approach comes from [research.md](./research.md):

- **New vertical slice** `packages/features/session-packs`, with repositories, services, DI modules and containers. There are six new Prisma models; no existing columns change.
- **Database-enforced balance.** A conditional UPDATE plus a CHECK constraint enforces the balance, and redemptions follow a *reserve → attach → release-on-failure* lifecycle. This covers regular, seat and recurring bookings without restructuring the booking transaction (R-2, R-3).
- **Small booking-flow change.** An injected `SessionPackBookingService` hooks into `RegularBookingService` at three points. When a pack is applied, the price is treated as 0, so payment is skipped and the booking is marked `paid` (R-4).
- **Signed pack access token** (JWS, 24 h). It is minted after the existing booker email-code verification, or from the Manage pack link, and is kept in `sessionStorage` so it works in embeds (R-5).
- **Separate payment capability.** A new optional `IPackCheckoutService` for payment apps uses **pull-based payment confirmation**: the server checks the provider API for the exact amount and currency, and activation is idempotent. It is implemented for Stripe (Checkout Session; works without the disabled Stripe webhook), PayPal, HitPay and the mock app (R-6).
- **Two ways sessions come back** (R-7, R-8):
  - Explicit, idempotent return calls from every existing cancellation path, plus carry-over on reschedule.
  - A 10-minute reconciliation sweep as a safety net. It catches missed returns, stale reservations and unconfirmed payments.
- **Emails.** Five new standalone pack emails, and a "Paid with pack" block in booking emails that is filtered per recipient (R-12).
- **Flag and audit.** An instance-wide `session-packs` feature flag (R-15) and a dedicated purchase audit table (R-14).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js (repo default), React 18/19 via Next.js 16.4

**Primary Dependencies**:

- Next.js App Router plus `pages/api` booking endpoints
- tRPC 11
- Prisma 6.16 with PostgreSQL
- Zod 3.25
- `@evyweb/ioctopus` DI
- `jose` 4.15 (already a dependency) for the pack access token
- `stripe` SDK (already used by `stripepayment`)
- Existing PayPal and HitPay clients in `packages/app-store`
- `@calcom/emails` (BaseEmail plus React templates)
- `@calcom/i18n`
- Unkey-backed `checkRateLimitAndThrowError`

No new dependencies.

**Storage**: PostgreSQL. Six new tables: `SessionPack`, `SessionPackCoverage`, `SessionPackPurchase`, `SessionPackMember`, `SessionPackRedemption`, `SessionPackAuditEntry`. Hand-written SQL adds a CHECK constraint and partial unique indexes. A seed migration adds the `session-packs` feature flag. See [data-model.md](./data-model.md).

**Testing**:

- Vitest unit tests (`*.test.ts`, colocated, `TZ=UTC`)
- Vitest integration tests against real Postgres (`*.integration-test.ts`, `VITEST_MODE=integration`), using the `bookingScenario` helpers for booking flows
- Playwright E2E (`apps/web/playwright/session-packs.e2e.ts`) with `mock-payment-app`
- Coverage of at least 80% on new code

**Target Platform**: Cal.diy web app (self-hosted or Vercel) and the embed. Cron routes are triggered by Vercel cron or GitHub Actions. API v2 and Platform atoms are out of scope (A-18).

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web`, `packages/*`).

**Performance Goals**:

- Pack resolution plus reservation adds no more than one indexed lookup and one single-row conditional UPDATE to the booking request, under 20 ms p95 extra. The booking success rate is unchanged (SC-006).
- The Booker `lookup` returns in under 150 ms p95, using indexed `buyerEmail`/member `email` and `eventTypeId, status`.
- Cron batches of 100 rows finish in under 30 s.

**Constraints**:

- Zero overspend under concurrency (SC-003).
- Every cancellation returns exactly one session (SC-004).
- No pack data is disclosed without email proof or the manage link (SC-005).
- Secondary effects never block bookings (FR-027).
- Public endpoints are rate limited (FR-042).
- No `as any`, `select` only, `ErrorWithCode` outside tRPC, no Prisma outside repositories, and no app-store → features imports.

**Scale/Scope**:

- Instance-wide. Practices with tens of hosts.
- Up to 100 sessions per pack and 1,000 after adjustment, 5 members per purchase, and an estimated tens of thousands of purchases per large instance.
- Six new tables, about 40 new files, and about 15 touched existing files, delivered as about 13 PRs (R-21).

All Technical Context unknowns are resolved in [research.md](./research.md). No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates below come from the repository's binding rules: `CLAUDE.md` and `agents/rules/*` (research R-0).

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|--------------|-------------|----------|
| G1 | Vertical slice and feature boundaries (`architecture-vertical-slices`, `architecture-feature-boundaries`) | PASS | PASS | All domain code lives in `packages/features/session-packs`. Other features call its services through DI containers. |
| G2 | No circular dependencies; features don't import tRPC; app-store doesn't import features (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS | Provider adapters in app-store depend only on `packages/types` and lib. Webhook "nudge" wiring is injected from `apps/web` (contracts/http-routes.md). tRPC hooks live in `apps/web/modules/session-packs`. |
| G3 | Repository pattern: Prisma only in `*Repository.ts`; no business logic in repositories (`data-repository-pattern`, `data-repository-methods`) | PASS | PASS | `PrismaSessionPackRepository`, `PrismaSessionPackPurchaseRepository`, `PrismaSessionPackRedemptionRepository`, `PrismaSessionPackCoverageRepository`, `PrismaSessionPackAuditRepository`. Rules such as eligibility, bounds and member limits live in services. Repositories expose generic methods (`findByUid`, `reserveSessions`, `markReturnedByBookingIds`). |
| G4 | DTOs at boundaries; no Prisma types reach tRPC or UI (`data-dto-boundaries`) | PASS | PASS | DTOs in `packages/lib/dto/session-packs/` use string-literal unions for statuses. |
| G5 | `select` not `include`; never expose `credential.key` (`data-prefer-select-over-include`, CLAUDE.md) | PASS | PASS | Credential keys are read only inside `getPackCheckoutService` and never returned. All repositories use `select`. |
| G6 | DI with moduleLoader (`patterns-dependency-injection`) | PASS | PASS | Tokens in `session-packs/di/tokens.ts`. Modules and containers follow the `feature-opt-in` example. `RegularBookingService.module.ts` gains a `sessionPackBookingService` dependency. |
| G7 | Conditionals at entry points (`patterns-factory-pattern`) | PASS | PASS | Pack branching in the booking flow is confined to one injected service. Provider differences sit behind `IPackCheckoutService` plus a registry. |
| G8 | Error handling (`quality-error-handling`) | PASS | PASS | `ErrorWithCode` in services. `TRPCError` only in routers. A single non-disclosing message for pack refusals. |
| G9 | No O(n²); scale-aware (`performance-avoid-quadratic`) | PASS | PASS | Indexed lookups. Batch returns use `IN (…)` with a set. Crons are cursor-paginated. Purchase grouping uses maps. |
| G10 | Day.js only when timezone-aware (`performance-dayjs-usage`) | PASS | PASS | Expiry math uses native `Date`/date-fns. The Booker display reuses existing formatting. |
| G11 | i18n for all strings (CLAUDE.md, FR-044) | PASS | PASS | All keys in `packages/i18n/locales/en/common.json`. Emails use the recipient's locale. |
| G12 | Permission checks in `page.tsx`, not `layout.tsx` | PASS | PASS | contracts/http-routes.md |
| G13 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Booking body and response fields and the webhook `sessionPack` field are all optional and additive. API v1/v2 untouched. |
| G14 | Tests: 80%+ on new code (`testing-coverage-requirements`) | PASS | PASS | Testing plan in research R-20. Concurrency and idempotency integration tests are mandatory. |
| G15 | Don't modify `*.generated.ts` (CLAUDE.md, `patterns-app-store`) | PASS | PASS | The pack checkout registry is hand-written (`packCheckoutServices.ts`). |
| G16 | PR size: under 500 lines and 10 files (CLAUDE.md) | PASS (plan) | PASS (plan) | Thirteen dependency-ordered PRs (R-21). Each is flag-guarded. |
| G17 | "Ask first": schema changes, multi-package changes (CLAUDE.md Boundaries) | FLAG | FLAG | Nobody is available to ask, so this is recorded as a decision. The schema is additive only. PR 1 must get reviewer sign-off before merge. The multi-package scope is inherent to the feature. See Complexity Tracking. |
| G18 | Comments explain why, not what (`quality-code-comments`) | n/a | n/a | Implementation-time rule. |

**Result**: There are no unjustified violations. G17 is a process gate that needs human sign-off at PR time; it is recorded in Complexity Tracking, not waived.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-host.md
│   ├── trpc-public.md
│   ├── booking-api.md
│   ├── pack-checkout-service.md
│   ├── http-routes.md
│   └── emails-and-webhooks.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 6 models, 6 enums, back-relations
└── migrations/
    ├── <ts>_add_session_packs/migration.sql        # tables + CHECK + partial unique indexes
    └── <ts>_seed_session_packs_feature/migration.sql

packages/features/session-packs/                    # NEW vertical slice
├── lib/
│   ├── schemas.ts                                  # Zod input schemas (shared with tRPC)
│   ├── normalizeEmail.ts
│   ├── packAccessToken.ts                          # jose sign/verify (R-5)
│   ├── manageToken.ts                              # random token + sha256 (R-11)
│   └── selectPurchaseOrder.ts                      # FR-021 ordering
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackCoverageRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts      # conditional activate/adjust/close, advisory lock
│   ├── PrismaSessionPackRedemptionRepository.ts    # reserve/attach/release/return/carryOver (single tx each)
│   ├── PrismaSessionPackMemberRepository.ts
│   └── PrismaSessionPackAuditRepository.ts
├── services/
│   ├── SessionPackService.ts                       # CRUD, duplicate, archive, coverage diff
│   ├── SessionPackCoverageService.ts               # search, approve/decline/withdraw
│   ├── SessionPackPurchaseService.ts               # checkout, confirmPayment, add holder, adjust, close
│   ├── SessionPackRedemptionService.ts             # reserve/attach/release/returnForBookings/carryOver
│   ├── SessionPackBookingService.ts                # resolvePackForBooking + booking hooks (R-4)
│   ├── SessionPackAccessService.ts                 # verifyEmail→token, lookup, manage link ops, members
│   ├── SessionPackNotificationService.ts           # emails (best-effort), running-low/expiring guards
│   └── SessionPackReconciliationService.ts         # cron jobs (R-6, R-7, R-16)
├── di/
│   ├── tokens.ts
│   └── *.module.ts / *.container.ts                # one per service/repository (feature-opt-in pattern)
└── **/*.test.ts, **/*.integration-test.ts

packages/features/di/tokens.ts                      # + SESSION_PACKS_DI_TOKENS
packages/features/flags/config.ts                   # + "session-packs"
packages/features/bookings/
├── lib/bookingCreateBodySchema.ts                  # + sessionPackPurchaseUid, packAccessToken
├── lib/service/RegularBookingService.ts            # resolve → reserve → attach; price override; webhook field
├── lib/service/RecurringBookingService.ts          # reserve N once, pass packReservation
├── lib/handleSeats/**                              # seat reserve/attach; seat move/cancel hooks
├── lib/handleNewBooking/createBooking.ts           # paid=true when pack applied
├── lib/handleCancelBooking.ts                      # returnForBookings (single/series/seat)
└── di/RegularBookingService.module.ts              # + sessionPackBookingService dep
packages/features/credentials/handleDeleteCredential.ts   # return before bulk cancel
packages/features/users/lib/deleteUser.ts           # delete packs/purchases first
packages/lib/dto/session-packs/*.ts                 # DTOs

packages/types/PackCheckoutService.d.ts             # NEW interface
packages/types/Calendar.d.ts                        # + CalendarEvent.sessionPack?
packages/app-store/_utils/payments/
├── packCheckoutServices.ts                         # hand-written registry
└── getPackCheckoutService.ts
packages/app-store/{stripepayment,paypal,hitpay,mock-payment-app}/lib/PackCheckoutService.ts
packages/app-store/{paypal,hitpay}/api/webhook.ts   # additive calpack_ branch via injected hook
packages/app-store/hitpay/api/callback.ts           # return on cancel path

packages/trpc/server/routers/viewer/sessionPacks/   # NEW host router (contracts/trpc-host.md)
packages/trpc/server/routers/publicViewer/sessionPacks/  # NEW public router (contracts/trpc-public.md)
packages/trpc/server/routers/viewer/bookings/
├── requestReschedule.handler.ts                    # return session
├── confirm.handler.ts                              # return on reject (single/recurring)
└── get.handler.ts (+ repository select)            # "Paid with pack" label

packages/emails/
├── templates/pack-*.ts                             # 5 BaseEmail classes
├── src/templates/Pack*.tsx, src/components/PaidWithPackInfo.tsx
├── src/templates/BaseScheduledEmail.tsx            # pack block replaces price block
├── lib/sessionPackRecipientView.ts                 # per-recipient filtering
└── session-pack-email-service.ts
packages/i18n/locales/en/common.json                # new keys

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/page.tsx
├── app/(use-page-wrapper)/packs/[uid]/page.tsx
├── app/(use-page-wrapper)/packs/holders/[purchaseUid]/page.tsx
├── app/(booking-page-wrapper)/[user]/packs/[slug]/{page.tsx,embed/page.tsx}
├── app/(booking-page-wrapper)/packs/checkout/[purchaseUid]/page.tsx
├── app/(booking-page-wrapper)/manage-pack/[token]/page.tsx
├── app/api/session-packs/checkout/return/route.ts
├── app/api/cron/session-packs-reconcile/route.ts
├── app/api/cron/session-packs-daily/route.ts
├── modules/session-packs/{views,components,hooks}/  # tRPC hooks live here (not in features)
├── modules/users/views/users-public-view.tsx       # Packs tab
├── modules/bookings/components/BookEventForm/*     # Your sessions panel, Book with pack label
├── modules/bookings/components/event-meta/Details.tsx  # hide price when pack selected
├── modules/shell/navigation/Navigation.tsx, modules/shell/Kbar.tsx
├── modules/feature-flags/hooks/useFlags.ts         # + "session-packs": false
├── playwright/session-packs.e2e.ts
└── vercel.json                                     # 2 crons
packages/features/bookings/Booker/**/store          # selected pack + token state
.github/workflows/cron-session-packs-{reconcile,daily}.yml
```

**Structure Decision**: This uses the existing monorepo layout. Domain logic goes in a new `packages/features/session-packs` slice, which is framework-agnostic and wired with DI. Provider adapters go in each payment app under `packages/app-store`. APIs go in `packages/trpc` routers. UI and routes go in `apps/web`, with tRPC hooks in `apps/web/modules/session-packs`. Existing booking, cancellation, email and payment code is touched only at the integration points listed above.

## Phase 0: Research (complete)

See [research.md](./research.md), entries R-0 to R-21. Key decisions:

| Topic | Decision |
|-------|----------|
| Atomic sessions | Reserve, attach, release, using a conditional UPDATE, a CHECK constraint and a stale-reservation sweep |
| Proof of email | JWS pack access token (24 h, `sessionStorage`), minted after the existing code verification or from the Manage pack link |
| Payments | New optional `IPackCheckoutService`. Pull-based exact-amount confirmation, idempotent. Stripe, PayPal, HitPay and mock in v1. Alby and BTCPay deferred. |
| Returns | Explicit idempotent `returnForBookings` from about ten cancellation paths, plus a reconciliation sweep |
| Reschedule | Carry-over redemption, which ignores expiry, closure and the flag |
| Coverage | Approval workflow with a **Requests** tab and email. Personal event types only in v1. |
| Audit | Dedicated `SessionPackAuditEntry`. Booking audit is not wired into booking flows and is organization-gated. |
| URLs | `/{user}/packs/{slug}`, `/{user}?tab=packs`, `/manage-pack/{token}` |

**Recorded deviations and refinements of spec assumptions**:

- **A-19, reuse of payment-success handling and booking audit.**
  - Not feasible as written: `Payment.bookingId` is required, the Stripe webhook is disabled in this edition, and booking audit is booking-scoped and unwired.
  - Replaced by a pack checkout capability (R-6) and a dedicated audit table (R-14).
  - Revenue still goes to the host's own payment account.
- **A-17, which apps count as a payment app.**
  - **Packs** is visible to any user with a payment app.
  - Selling requires an app with pack checkout capability (Stripe, PayPal, HitPay, mock in v1).
  - Users with only Alby or BTCPay see an explanatory empty state.
- **FR-005, which event types can be covered.** Coverage is limited to personal (non-team) event types in v1 (R-9).

## Phase 1: Design & Contracts (complete)

- **Data model**: [data-model.md](./data-model.md). Entities, fields, constraints, indexes, the purchase and redemption state machines, invariants and validation schemas.
- **Contracts**:
  - [contracts/trpc-host.md](./contracts/trpc-host.md): the `viewer.sessionPacks.*` host API (packs, coverage requests, holders).
  - [contracts/trpc-public.md](./contracts/trpc-public.md): the `viewer.public.sessionPacks.*` API for the Booker, sales page and Manage pack.
  - [contracts/booking-api.md](./contracts/booking-api.md): the booking endpoint additions and server behaviour, including reschedule, recurring and seats.
  - [contracts/pack-checkout-service.md](./contracts/pack-checkout-service.md): the provider capability and confirmation rules.
  - [contracts/http-routes.md](./contracts/http-routes.md): pages, Booker UI changes, the checkout return route, crons and navigation.
  - [contracts/emails-and-webhooks.md](./contracts/emails-and-webhooks.md): the pack emails, the per-recipient "Paid with pack" block, and the webhook field.
- **Validation guide**: [quickstart.md](./quickstart.md). Scenarios S1 to S8 map to user stories 1 to 8.
- **Agent context**: This Spec Kit installation has no `update-agent-context` script (`.specify/scripts/bash/` contains only `check-prerequisites`, `common`, `create-new-feature`, `resolve-template`, `setup-plan` and `setup-tasks`). `CLAUDE.md` is left unchanged.

**Post-design Constitution Check**: re-evaluated in the table above. All gates still PASS, and G17 remains a recorded sign-off item.

### Requirement → design traceability

| Requirements | Design element |
|--------------|----------------|
| FR-001–FR-004 | `SessionPackService` and `trpc-host` packs procedures; `SessionPack` model; purchase copies the session total and price |
| FR-005–FR-009 | `SessionPackCoverageService`, `searchEventTypes`, `coverageRequests.*`, `SessionPackCoverage.status`; public `pack` grouping |
| FR-010–FR-014 | `startCheckout`, `IPackCheckoutService`, `confirmPayment`, `holders.add`, `manageTokenHash` plus rotation |
| FR-015–FR-018 | `manage.*` procedures, `/manage-pack/{token}`, `SessionPackMember` |
| FR-019–FR-027 | Booker panel, `verifyEmail`/`lookup`, `SessionPackBookingService`, reserve/attach/release, price override, best-effort side effects |
| FR-028–FR-032 | carry-over, `returnForBookings` at every path plus the sweep, recurring reserve N, per-seat redemptions |
| FR-033–FR-035 | `holders.*`, `adjustSessions` bounds, bookings-list label with select-only projection |
| FR-036–FR-038 | five pack emails, `PaidWithPackInfo` with recipient filtering, `lowBalanceNotifiedAt`/`expiryNotifiedAt` |
| FR-039 | `session-packs` flag gating matrix (R-15) |
| FR-040 | `SessionPackAuditEntry`, written in-transaction for balance changes |
| FR-041 | webhook `sessionPack.purchaseId` |
| FR-042 | `checkRateLimitAndThrowError` per IP and per email on all public procedures |
| FR-043 | `normalizeEmail` at every write and lookup |
| FR-044 | i18n keys and recipient-locale emails |

### Risks

| Risk | Mitigation |
|------|------------|
| A cancellation path is missed, or a new one is added later | The reconciliation sweep returns orphaned `USED` redemptions within 10 minutes. An integration test enumerates the known paths. |
| A slow provider API on the return URL | The return route redirects to the result page, which polls. The cron confirms later. |
| The `RegularBookingService` handler is large and touching it is risky | Three narrow hook points behind one injected service. No change when no pack fields are sent, which existing booking tests cover. |
| The `/{user}/packs/embed` route collision | Pack slug `embed` is reserved, and the route forwards to the event-type embed (R-10). |
| Rate limiting is disabled without Unkey | Same as the rest of the app. This is documented in the self-hosting notes. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G17 – additive schema change (6 tables) without prior "Ask first" approval | The feature needs persistent packs, purchases, members, redemptions and audit (spec Key Entities). Nobody is available to ask, per the user's instructions. | There is no schema-free alternative: storing these in `Booking.metadata` or `User.metadata` can't enforce atomic balances or uniqueness. PR 1 is isolated so a reviewer can sign it off before anything depends on it. |
| G17 – changes span several packages (prisma, features, app-store, trpc, emails, types, web) | Packs cut across payments, bookings, emails and UI by nature. | Single-package placement would break the architecture rules (G2). This is mitigated by the 13-PR, flag-guarded delivery (R-21). |
| New payment capability (`IPackCheckoutService`) alongside `IAbstractPaymentService` | The existing interface and the `Payment` table are bound to bookings, and the Stripe webhook is disabled (R-6). | Making `Payment.bookingId` nullable would ripple through booking, API v1/v2 and the app-store payment code. That is a larger and riskier change than one small optional interface. |
| Reconciliation sweep in addition to explicit return calls | There are about ten independent cancellation paths and no shared function (R-7). SC-004 requires 100%. | Explicit calls alone can't guarantee coverage of future paths. A sweep alone delays balance updates by up to 10 minutes. |
