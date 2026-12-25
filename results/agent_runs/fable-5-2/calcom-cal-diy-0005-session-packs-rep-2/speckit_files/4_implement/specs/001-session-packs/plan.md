# Implementation Plan: Session Packs — sell sessions in bundles

**Branch**: `001-session-packs` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A host defines a pack of sessions, sells it from a public page through a payment app installed on their account, and clients spend sessions when they book, identified by an email address they have shown to be theirs.

Technical approach, from [research.md](./research.md):

- A new vertical slice, `packages/features/session-packs`, with repositories, services and DI modules; new Prisma models for packs, coverage, purchases, payments, members, session uses, email confirmations and an append-only audit trail ([data-model.md](./data-model.md)).
- A session is taken **inside the existing booking and seat transactions** through a callback, guarded by a row lock, a conditional update and a database check constraint, so a pack-paid booking and its session exist together or not at all.
- One idempotent return primitive and one move primitive, called from every place a booking is cancelled, declined, lapsed or rescheduled. A reschedule of a pack booking never inherits `paid`; the session either moves or the new booking stands on its own.
- Purchases have their own payment record and a small per-app checkout provider. Activation always asks the payment provider for the payment's state and compares amount, currency and receiving account; it is triggered by a pack-only notification endpoint and by a reconciliation task.
- Email control is proven by session, by arriving from the Manage pack page (scoped to that pack), or by the existing one-time code, remembered for 30 days in an `httpOnly` cookie backed by a table. The proof reaches the booking service from the server, never from the request body.
- Everything sits behind the instance flag `session-packs`, and all new pages live under existing top-level routes so that no user or event type named "packs" is shadowed.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js as required by the monorepo (Yarn 4, Turborepo)

**Primary Dependencies**: Next.js 16 (App Router for pages and route handlers, Pages Router for raw-body API routes), React 18, tRPC 11, Prisma 6.16, Zod 3, NextAuth, `@evyweb/ioctopus` for DI, Tailwind CSS, `@calcom/ui`, the existing payment apps in `packages/app-store` (Stripe SDK, PayPal client), `@calcom/emails` (React email templates). No new dependency.

**Storage**: PostgreSQL through Prisma. Nine new tables, two migrations (tables, flag seed). No change to existing tables.

**Testing**: Vitest unit tests (`*.test.ts`) and database integration tests (`*.integration-test.ts`, already wired in `vitest.workspace.ts`), run with `TZ=UTC`; Playwright E2E (`apps/web/playwright/*.e2e.ts`) using the mock payment app.

**Target Platform**: The web app (`apps/web`) on Node.js, self-hosted or Vercel; public booking pages and the embed in current browsers.

**Project Type**: Web application in a Yarn/Turbo monorepo (feature packages + Next.js app).

**Performance Goals**: Your sessions listed within 2 s of a confirmed email for 95% of bookings (SC-010); taking a session adds one row lock, one update and two inserts to the existing booking transaction; no added query on bookings that do not name a pack beyond one indexed existence check per reschedule or cancellation.

**Constraints**: Never more sessions in use than the purchase's total under any concurrency (SC-003); no pack information without proof of email control (SC-004); activation only on a matching confirmed payment (SC-007); no breaking change to API v1/v2 or to existing booking request and response shapes (additive, optional fields only); pull requests under 500 changed lines and 10 code files each.

**Scale/Scope**: Instance-wide feature; tens of thousands of purchases and hundreds of thousands of session uses per instance are expected to be comfortable with the indexes defined. Eight user stories, 52 functional requirements, about 7 new pages, about 30 tRPC procedures, 4 new HTTP routes, 5 new emails, and touch points in 11 existing booking files.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles. The gates below are taken from the repository's own binding rules (`CLAUDE.md`, `agents/rules/`). Running `/speckit-constitution` later may add gates; this section should then be re-checked.

| Gate (source) | Before research | After design |
|---------------|-----------------|--------------|
| Vertical slice per domain; feature boundaries (`architecture-vertical-slices`, `architecture-feature-boundaries`) | PASS | PASS: all domain code in `packages/features/session-packs`; bookings code calls it through one service entry point and a transaction callback |
| No circular dependencies; `packages/features` does not import `@calcom/trpc`; `packages/app-store` does not import `@calcom/features` (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS: provider interface declared in `packages/types`, implemented in `packages/app-store`; tRPC hooks and UI in `apps/web/modules/session-packs`; the "can manage event type" rule moves down into `packages/features/eventtypes` |
| Database access only in repositories, `select` not `include`, no business logic in repositories (`data-repository-pattern`, `data-prefer-select-over-include`, `data-repository-methods`) | PASS | PASS: new repositories take an optional transaction client; guarded updates are data access, the decision to call them is in services |
| DTOs at boundaries, in `packages/lib/dto`, no Prisma types in the client (`data-dto-boundaries`) | PASS | PASS: DTOs listed in the data model |
| Dependency injection with module loaders (`patterns-dependency-injection`) | PASS | PASS: `di/` with tokens, modules and containers |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS: `ErrorCode.SessionPackNotUsable` |
| Never expose `credential.key`; no secrets committed (`CLAUDE.md`) | PASS | PASS: credential keys are read only server-side by providers; the Manage token is stored hashed and encrypted and never returned by an API |
| No breaking API changes (`api-no-breaking-changes`) | PASS | PASS: one optional request field on the web booking routes, optional response and webhook fields; API v1/v2 untouched |
| No O(n²); Day.js only where needed (`performance-*`) | PASS | PASS: lookups by indexed keys; `date-fns` and native `Date` |
| Translations for every UI string (`CLAUDE.md`) | PASS | PASS: `packages/i18n/locales/en/common.json` |
| Permission checks in `page.tsx`, not layouts (`CLAUDE.md`) | PASS | PASS |
| Test coverage for new code, type check before tests (`testing-coverage-requirements`, `ci-type-check-first`) | PASS | PASS: unit, integration and E2E layers in the quickstart |
| Feature flag seeded by migration (`data-prisma-feature-flags`) | PASS | PASS |
| Pull requests under 500 lines and 10 files (`CLAUDE.md`, `quality-pr-creation`) | PASS with plan | PASS with plan: delivered as the sequence under [Delivery slices](#delivery-slices) |
| "Ask first": schema changes, changes across packages (`CLAUDE.md`) | **Needs approval** | **Needs approval**: unavoidable for this feature and nobody was available; recorded in Complexity Tracking and in research "Open points for review". Not blocking planning; must be approved before the first pull request merges |

No gate fails. One gate needs a human decision that planning cannot give.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-api.md
│   ├── http-endpoints.md
│   └── pages-emails-webhooks.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + SessionPack* models and enums
└── migrations/
    ├── <ts>_add_session_packs/                    # tables, CHECK constraint, partial unique indexes
    └── <ts>_seed_session_packs_feature/           # Feature row, disabled

packages/features/session-packs/                   # new vertical slice
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts     # row lock, guarded take/return/activate
│   ├── PrismaSessionPackUseRepository.ts
│   ├── PrismaSessionPackCoverageRepository.ts
│   ├── PrismaSessionPackEmailConfirmationRepository.ts
│   └── PrismaSessionPackAuditRepository.ts
├── services/
│   ├── SessionPackService.ts                      # definitions: validate, create, edit, duplicate, archive, delete
│   ├── SessionPackCoverageService.ts              # Valid for, search, consent, "is covered"
│   ├── SessionPackPurchaseService.ts              # checkout, activateIfPaid, manual add, close, adjust, links
│   ├── SessionPackRedemptionService.ts            # assertUsable, take (FR-025 to FR-032)
│   ├── SessionPackUseService.ts                   # returnForBooking, moveOnReschedule
│   ├── SessionPackEmailProofService.ts            # session, Manage-link and code confirmations
│   ├── SessionPackManageService.ts                # Manage pack page, members
│   ├── SessionPackBookerService.ts                # Your sessions listing
│   ├── SessionPackNotificationService.ts          # purchased, low, expiring, members changed, coverage requested
│   └── SessionPackMaintenanceService.ts           # hourly sweep
├── lib/
│   ├── normalizeEmail.ts
│   ├── manageToken.ts                             # generate, hash, encrypt
│   ├── assertSessionPacksEnabled.ts               # flag guard
│   └── schemas.ts                                 # Zod: pack fields and limits
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
└── **/*.test.ts, **/*.integration-test.ts

packages/features/eventtypes/lib/canManageEventType.ts   # rule extracted from eventOwnerProcedure
packages/features/flags/config.ts                        # + "session-packs"
packages/features/tasker/                                # + sessionPackReconcilePayment task

packages/features/bookings/                              # existing files, minimal edits
├── lib/bookingCreateBodySchema.ts                       # + sessionPackPurchaseUid
├── lib/service/RegularBookingService.ts                 # assertUsable, zero-price override, callback, no paid inheritance
├── lib/service/RecurringBookingService.ts               # cap occurrences, stop on refusal
├── lib/handleNewBooking/createBooking.ts                # inTransaction callback; move or return on reschedule
├── lib/handleSeats/create/createNewSeat.ts              # inTransaction callback (per seat)
├── lib/handleSeats/cancel/cancelAttendeeSeat.ts         # return (seat)
├── lib/handleSeats/lib/lastAttendeeDeleteBooking.ts     # return
├── lib/handleSeats/reschedule/**                        # move (seat)
├── lib/handleCancelBooking.ts                           # return (single and recurring)
└── repositories/BookingRepository.ts                    # return in the managed-event cancellation method

packages/types/SessionPackCheckout.d.ts                  # provider interface
packages/types/Calendar.d.ts                             # + sessionPackPurchaseUid
packages/app-store/stripepayment/lib/SessionPackCheckout.ts
packages/app-store/paypal/lib/SessionPackCheckout.ts
packages/app-store/mock-payment-app/lib/SessionPackCheckout.ts
packages/app-store/_utils/payments/sessionPackCheckoutProviders.ts   # app slug → provider

packages/lib/dto/SessionPack*.ts                         # DTOs
packages/lib/errorCodes.ts                               # + SessionPackNotUsable

packages/trpc/server/routers/viewer/sessionPacks/        # _router.ts, *.handler.ts, *.schema.ts
packages/trpc/server/routers/publicViewer/sessionPacks/  # _router.ts, *.handler.ts, *.schema.ts
packages/trpc/server/routers/viewer/bookings/
├── confirm.handler.ts                                   # return on decline
├── requestReschedule.handler.ts                         # return
└── get.handler.ts, getBookingDetails.handler.ts         # + paidWithSessionPack
packages/trpc/server/routers/publicViewer/event.handler.ts   # + hasSessionPacks

packages/emails/
├── templates/session-pack-*.ts                          # purchased, running low, expiring, members changed, coverage requested
├── src/templates/SessionPack*.tsx
├── src/components/PaidWithSessionPack.tsx               # block for booking emails
└── email-manager.ts                                     # per-recipient pack block

apps/web/
├── app/(use-page-wrapper)/(main-nav)/event-types/packs/
│   ├── page.tsx, new/page.tsx, [packId]/page.tsx, requests/page.tsx
├── app/(use-page-wrapper)/payment/
│   ├── packs/[user]/[pack]/page.tsx                     # sales page
│   ├── pack-purchased/[purchaseUid]/page.tsx
│   └── pack/[token]/page.tsx                            # Manage pack
├── app/api/session-packs/
│   ├── email-confirmation/route.ts
│   └── manage/book/route.ts
├── app/api/cron/session-packs/route.ts
├── pages/api/session-packs/payment/[app]/webhook.ts     # raw body
├── pages/api/book/event.ts, recurring-event.ts          # resolve email proof into bookingMeta
├── modules/session-packs/
│   ├── views/                                           # packs list, pack form, holders, requests, sales, purchased, manage
│   ├── components/                                      # ValidForPicker, HoldersTable, MembersList, ...
│   ├── booker/                                          # UseSessionPack, YourSessions, EmailCodeStep
│   └── hooks/                                           # tRPC hooks
├── modules/bookings/components/BookEventForm/           # mount the pack control, hide price, button label
├── modules/bookings/components/BookingList*, BookingDetailsSheet.tsx   # "Paid with pack" label
├── modules/users/views/users-public-view.tsx            # Packs tab
├── modules/shell/navigation/Navigation.tsx              # Packs item
├── playwright/session-packs.e2e.ts
└── vercel.json                                          # + hourly cron

packages/i18n/locales/en/common.json                     # strings
```

**Structure Decision**: The repository's existing layout is used as it is: domain logic as a new vertical slice in `packages/features/session-packs`; tRPC routers in `packages/trpc`; pages in `apps/web/app` and web-only UI and hooks in `apps/web/modules/session-packs`; payment-provider code next to each app in `packages/app-store`; emails in `packages/emails`. Existing booking files receive small, named hooks rather than pack logic. API v2 (`apps/api/v2`) and Platform atoms are not touched.

## Design overview

Details and rejected alternatives are in [research.md](./research.md); this is the map from requirements to design.

| Requirements | Design element | Reference |
|--------------|----------------|-----------|
| FR-001 to FR-005 | `SessionPackService`, `viewer.sessionPacks` owner procedures, Zod limits in `lib/schemas.ts` | data-model "SessionPack"; contracts/trpc-api |
| FR-006 to FR-010 | `SessionPackCoverageService`, coverage states, `canManageEventType`, live check for owner-managed rows | research R6 |
| FR-011 to FR-016 | `SessionPackPayment`, `SessionPackCheckoutProvider`, `activateIfPaid`, pack webhook, reconciliation task, hourly cleanup | research R3, R4, R11 |
| FR-017, FR-042 to FR-045 | Holders procedures; owner-only check by loading the specific pack | contracts/trpc-api |
| FR-018 to FR-024, FR-026 | `SessionPackEmailProofService`, `cal_sp_ec` cookie, uniform Booker control, `listForBooker` | research R5; contracts/http-endpoints |
| FR-025, FR-027 to FR-033 | `SessionPackRedemptionService.assertUsable` and `.take` inside the booking and seat transactions; check constraint | research R1 |
| FR-034 to FR-037 | `SessionPackUseService.returnForBooking` and `.moveOnReschedule`; call-site table; no `paid` inheritance | research R2 |
| FR-038 to FR-041 | Manage pack page, token hashed and encrypted, scoped confirmation for "Book with this pack" | research R5, R7, R10 |
| FR-046 to FR-048 | Email templates, per-recipient block, reminder rules | research R10, R11; contracts/pages-emails-webhooks |
| FR-049 | `session-packs` flag and `assertSessionPacksEnabled` at every entry point | research R12 |
| FR-050 | `SessionPackAudit` written in-transaction | research R9 |
| FR-051 | `sessionPackPurchaseUid` on the calendar event and webhook payload | research R10 |
| FR-052 | `normalizeEmail` on write and on compare | research R12 |
| Edge case "Address clashes" | Routes only under `/event-types/` and `/payment/` | research R7 |

### Delivery slices

Each line is one pull request within the repository's size limits, mergeable in order behind the disabled flag. `/speckit-tasks` turns these into tasks.

1. Schema, migrations, flag, `AppFlags` entry, DTOs, error code.
2. Repositories and DI for packs and coverage; `canManageEventType` extraction.
3. `SessionPackService` and owner tRPC procedures (US1 backend).
4. Packs list and pack form pages, navigation item, translations (US1 UI).
5. Checkout provider interface, Stripe and mock providers, `SessionPackPurchaseService` (checkout, activation), pack webhook route, reconciliation task.
6. PayPal provider.
7. Sales page, Pack purchased page, Packs tab on the profile, Pack purchased email.
8. Email proof: service, cookie route, code request procedure, `listForBooker`.
9. Redemption: `assertUsable`, `take`, booking and seat transaction callbacks, booking schema field, proof resolution in the booking routes (US2 backend).
10. Booker UI: pack control, code step, Your sessions, button and price; booking page and bookings list label (US2 UI).
11. Return and move: `SessionPackUseService` and every call site; `paid` inheritance change (US3).
12. Coverage search, consent procedures, requests page, Coverage requested email (US4).
13. Manage pack page, members, Manage-link booking route, Pack members changed email (US5).
14. Holders: list, manual add, close, adjust, correct email, replace link (US6).
15. Recurring cap and seat-level uses in the Booker and services (US7).
16. Booking email block per recipient, webhook field, reminders and the maintenance cron (US8 and FR-047).
17. Integration stress test for SC-003, Playwright suite, security test for SC-004.

## Risks

| Risk | Mitigation |
|------|------------|
| A cancellation route is missed, now or later, and a session is not returned | Central primitive; integration test over the call-site table; hourly drift check and log |
| Stripe confirmations are not delivered on an instance (stubbed booking webhook, unconfigured pack webhook) | Reconciliation task activates from the provider's API without any webhook; setup documented in the quickstart |
| Rate limits are inactive without Unkey | Code-guess limit kept in the database; the rest documented as depending on the instance's limiter, as elsewhere in the product |
| The one-time code step costs conversions (spec assumption about PRD goal G2) | No step for signed-in clients, from Manage pack, or within 30 days on the same browser; to be confirmed at the design-partner review |
| Edits to `RegularBookingService` (2,700 lines) regress normal bookings | Changes limited to named hooks that are no-ops when no pack is involved; the existing booking test suites must stay green in every slice |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change and changes across several packages without prior sign-off ("Ask first" in `CLAUDE.md`) | The feature introduces new persistent entities and touches bookings, payments, emails, tRPC and the web app by its nature | No design keeps packs in one package or without tables; storing pack state in existing JSON columns would lose the transactional guarantees the spec requires. Approval is requested, not assumed |
| A second payment record (`SessionPackPayment`) and provider interface beside `Payment` and `IAbstractPaymentService` | `Payment` and its service are bound to a booking; a purchase has none | Making `Payment.bookingId` optional changes every existing reader of payments; a placeholder booking per purchase pollutes bookings, availability and webhooks |
| A dedicated audit table beside `BookingAudit` | Most pack actions have no booking, and the records must be written with the change, unconditionally | `BookingAudit` is keyed by booking, written asynchronously, and behind its own flag |
| Raw SQL in repositories (row lock, guarded updates, check constraint, partial unique indexes) | Needed for the "never more than the total, under any concurrency" guarantee | Read-then-write with the Prisma client alone is exactly the race the spec rules out |
