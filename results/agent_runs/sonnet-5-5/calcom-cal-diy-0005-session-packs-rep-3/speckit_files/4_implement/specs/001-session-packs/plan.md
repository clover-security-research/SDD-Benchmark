# Implementation Plan: Session Packs

**Branch**: `001-session-packs` (detached HEAD; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts define packs (sessions, price, validity, covered event types), sell them from a public page via an installed payment app, and clients spend sessions when booking, with no account, once they have proved control of their email. The approach, detailed in [research.md](./research.md):

- A new vertical slice `packages/features/session-packs/` (repositories, services, DI modules, email/reminder tasks) with new Prisma models ([data-model.md](./data-model.md)).
- Session spend, return and carry-over are done by **one atomic, conditional SQL update inside the booking-creation transaction**. A **ledger of redemptions** is the source of truth, and a partial unique index guarantees a session is returned at most once per booking.
- Pack purchase uses a **new pack-checkout capability on payment apps**, because `Payment.bookingId` is mandatory and the existing `IAbstractPaymentService.create` is booking-bound. Stripe needs a new confirmation endpoint, since the repo has no Stripe payment webhook.
- Email proof is a **one-time emailed code**, stored hashed, that yields a 30-day signed device cookie. Manage links are high-entropy tokens stored hashed.
- UI: public sales page and manage page in `apps/web/app/(booking-page-wrapper)/`, host Packs area under `apps/web/app/(use-page-wrapper)/`, and a "Your sessions" panel inside the Booker. tRPC is used for host-side operations only. Public flows use Next route handlers or server actions, because holders have no session.
- Instance switch: a `Feature` row `session-packs` (migration seeded, OPERATIONAL) read through the existing feature-flags repository.

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `.nvmrc`, React / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` DI, Trigger.dev/tasker, React Email templates in `packages/emails`, existing payment apps (stripepayment, paypal, alby, hitpay, btcpayserver). No new dependencies.

**Storage**: PostgreSQL via Prisma. New models `SessionPack`, `SessionPackEventType`, `SessionPackPurchase`, `SessionPackMember`, `SessionPackRedemption`, `SessionPackAuditEntry`, `SessionPackEmailProof`. New column `Booking.sessionPackPurchaseId` is deliberately NOT added. The link lives in the redemption ledger.

**Testing**: Vitest (`TZ=UTC yarn test`), including DB-backed integration tests (`*.integration-test.ts`) for concurrency and ledger invariants. Playwright E2E for the booking flow, run only with the `ready-for-e2e` label.

**Target Platform**: Cal.diy web app (`apps/web`); self-hosted, so the instance switch is a Feature flag. API v2 and Platform atoms are out of scope (spec assumption 12).

**Project Type**: Web application in a Yarn/Turbo monorepo.

**Performance Goals**: Pack lookup on email entry is one indexed query. Spend is a single conditional UPDATE. Purchase activation to email within 2 min p99 (SC-008), which tasker delivery supports.

**Constraints**: No `include` in Prisma, no business logic in repositories, `ErrorWithCode` outside tRPC, no barrel imports, `packages/features` must not import `@calcom/trpc`. Constitution check is done against these repository rules.

**Scale/Scope**: Hosts with up to 100 sessions per purchase, up to 5 members. The event type picker is capped (20 results, indexed prefix search) to avoid O(n²) scans.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it has no enforceable principles. The gates are the repository's own rules (`CLAUDE.md`, `agents/rules/*`).

| Gate | Status | Notes |
|------|--------|-------|
| Vertical slice under `packages/features` | PASS | `packages/features/session-packs/` |
| Repositories hold only data access, Prisma only there | PASS (with one note) | The atomic spend is a conditional write. It lives in the repository as a single `spendSession` data-access method. The decision (the rules) lives in `SessionPackRedemptionService`. |
| DI via moduleLoader, no static/new | PASS | Modules and containers for each service |
| `select`, never `include` | PASS | Enforced in repositories |
| No circular dependencies (lib → app-store → features → trpc → web) | PASS | Pack-checkout capability is declared as a type in `packages/types`. Stripe webhook lives in app-store and calls a callback interface registered by features at the web layer. App-store never imports features. |
| DTOs at boundaries, via Zod | PASS | `packages/lib/dto/` gets pack DTOs with string-literal status unions |
| `ErrorWithCode` in services | PASS | New `ErrorCode` entries |
| No breaking API changes | PASS | Additive only. Booking create body gets an optional `sessionPack` field. Webhook payload gets an optional `sessionPackPurchaseId`. |
| PR size ≤500 lines / ≤10 files | **VIOLATION, justified** | The feature is far larger. See Delivery Slicing and Complexity Tracking. |
| Schema change needs approval | NOTE | The spec explicitly needs new models. The migration ships in its own first slice. |
| 80% coverage on new code | PASS (planned) | Unit and integration tests per slice |
| UI strings in `en/common.json` | PASS (planned) | |

**Post-design re-check**: unchanged, and no new violations came out of Phase 1. The only open risk is booking-handler surface area (see research R3).

## Delivery Slicing

Each slice is an independently mergeable PR sequence that stays within the repo's size limits. `/speckit-tasks` should preserve this order.

1. **Schema and flag**: Prisma models, migration, `session-packs` Feature seed, DTOs, error codes.
2. **Pack definitions**: repositories, services, tRPC host router, Packs list/editor UI, event type picker, consent flow.
3. **Purchase**: pack-checkout capability, sales page, activation (idempotent), manual purchases, manage page (read-only).
4. **Email proof and panel**: proof codes, device cookie, lookup endpoint, Booker panel.
5. **Spend, return, carry-over**: booking-flow integration (single, recurring, seated), cancel/reject/request-reschedule/reschedule/delete paths, labels.
6. **Holders and members**: host holder views and adjustments, member management, link recovery.
7. **Emails, reminders, metrics, rollout**: pack emails, reminder tasks, booking email "Paid with pack" block, webhook purchase id, product measures, flag default.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── host-trpc.md
│   ├── public-http.md
│   ├── booking-integration.md
│   └── emails-and-events.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new models/enums
└── migrations/<ts>_session_packs/                  # tables, indexes, seed Feature row

packages/lib/dto/
└── SessionPack*.ts                                 # DTOs (Zod) with string-literal unions

packages/types/
└── PaymentService.d.ts                             # optional pack-checkout capability

packages/features/session-packs/
├── repositories/                                   # PrismaSessionPackRepository, ...PurchaseRepository, ...RedemptionRepository, ...AuditRepository, ...EmailProofRepository
├── services/                                       # SessionPackService, SessionPackPurchaseService, SessionPackRedemptionService, SessionPackEmailProofService, SessionPackMemberService, SessionPackConsentService, SessionPackReminderService
├── lib/                                            # manage-link token, device-proof cookie, eligibility rules, tasker (reminders, pending-purchase expiry)
├── di/                                             # tokens, *.module.ts, *.container.ts
└── emails inputs / types

packages/app-store/
├── stripepayment/api/webhook.ts                    # NEW pack-capable confirmation endpoint
└── {stripepayment,paypal,...}/lib/PaymentService.ts # implement pack-checkout capability where supported

packages/emails/
├── templates/ + src/templates/                     # pack purchased / running low / expiring / consent request; "Paid with pack" block in booking emails
└── email-manager.ts

packages/features/bookings/
├── lib/handleNewBooking/ + service/RegularBookingService.ts   # pack validation + atomic spend
├── lib/service/RecurringBookingService.ts          # all-or-nothing
├── lib/handleCancelBooking*, handleConfirmation / decline paths, reschedule, delete   # return / carry-over hooks
├── lib/bookingCreateBodySchema.ts                  # optional sessionPack field
└── Booker/components/                              # "Your sessions" panel, "Book with pack" button, recurring cap

packages/trpc/server/routers/viewer/sessionPacks/   # host-only procedures (_router, handlers, schemas)

apps/web/
├── app/(booking-page-wrapper)/packs/[user]/[slug]/ # sales page
├── app/(booking-page-wrapper)/packs/manage/[token]/ # manage page
├── app/(use-page-wrapper)/packs/                   # host list, editor, holders
├── app/api/session-packs/                          # public route handlers (checkout, proof, lookup, recover)
└── modules/session-packs/                          # tRPC hooks + views

packages/i18n/locales/en/common.json                # all UI/email strings
```

**Structure Decision**: Vertical slice in `packages/features/session-packs` per `agents/rules/architecture-vertical-slices.md`. tRPC-coupled hooks stay in `apps/web/modules/session-packs`, and API v2 is untouched.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds the PR size guideline | Spec covers schema, selling, booking integration, emails | Single PR would be unreviewable. Delivery Slicing splits by layer and dependency order. |
| New payment-app capability instead of reusing `create` | `Payment.bookingId` is required, and `create` is booking-bound | Faking a booking per purchase would pollute booking lists, emails and webhooks. |
| Redemption ledger plus counter | Needs exactly-once return and an audit trail (FR-022–024, FR-032) | A bare counter cannot be idempotent per booking. |
| Booking-flow edits across several handlers | Return paths exist in many places (R3) | A single DB-level hook is safer but cannot see all paths, so the plan adds a reconciling safety net. |
