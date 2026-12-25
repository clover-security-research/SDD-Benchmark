# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts define and sell bundles of sessions through a payment app they already have installed. Clients spend sessions when booking, identified by a verified email, with no account. The central engineering problem is the guarantee that sessions used never exceed sessions paid for (FR-016, SC-003), together with exactly-once return on every cancellation path (FR-023, SC-004).

Technical approach (details in [research.md](./research.md)):

- **Atomic claim, not post-hoc recording.** A session is claimed by one conditional SQL `UPDATE` on `PackPurchase` (`sessionsUsed + n <= sessionsTotal AND status = 'ACTIVE' AND not expired`) in the same database transaction as a `PackRedemption` row. The claim runs before the booking is created. A database `CHECK` constraint backs it up. If booking creation fails afterwards, the claim is compensated. A reconciliation cron repairs anything compensation could not.
- **One idempotent release function.** `PackRedemptionService.returnForBooking` is called from every known cancel, reject and request-reschedule path. A cron sweep finds `USED` redemptions whose booking is `CANCELLED` or `REJECTED` and returns them, which covers "any other process".
- **Reschedule carry-over.** The old redemption moves `USED → CARRIED_OVER` and a new `USED` redemption (`carriedOver=true`) is inserted in one transaction, before the original booking is cancelled. The release function ignores `CARRIED_OVER`, so net balance is unchanged.
- **Email proof without accounts.** The existing booker email-verification code flow (TOTP via `verifyCodeUnAuthenticated`) is reused. A successful check sets an HMAC-signed, HttpOnly session cookie listing proven emails. The lookup procedure is public and rate limited, and returns pack details only for emails with a valid proof. Unverified requests get an identical response whether or not packs exist (SC-005).
- **Purchases reuse payment apps** through a small `Payment` extension (nullable `bookingId` plus `packPurchaseId`) and a dispatch hook in the existing payment-success handling, so activation is idempotent and revenue goes to the owner's account.
- **Additive everywhere.** New tables, a new `Feature` row (`session-packs`), new tRPC routers, a new public route. Existing booking behaviour is unchanged when no pack is supplied (FR-036).

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `.nvmrc`; React 18 / Next.js App Router in `apps/web`

**Primary Dependencies**: Prisma + PostgreSQL, tRPC, Zod, `@evyweb/ioctopus` DI (moduleLoader pattern), Tailwind with `@calcom/ui`, existing `packages/emails` (React email templates), existing tasker and `apps/web/app/api/cron` routes. **No new third-party dependencies.**

**Storage**: PostgreSQL. New tables `SessionPack`, `SessionPackEventType`, `PackPurchase`, `PackMember`, `PackRedemption`, `PackAuditEntry`. One additive change to `Payment`. One new `Feature` seed row. See [data-model.md](./data-model.md).

**Testing**: Vitest (`TZ=UTC yarn test`) for unit and integration tests, including concurrency tests against a real database (`*.integration-test.ts`). Playwright E2E for the booker flow (run only with the `ready-for-e2e` label). The booking scenario harness in `packages/testing` and `mock-payment-app` serve the payment paths.

**Target Platform**: Cal.diy web app and embed. API v2 and Platform atoms are out of scope, but `RegularBookingService` is shared with API v2, so every change to it must be optional and default to current behaviour.

**Project Type**: Web application (Yarn/Turbo monorepo)

**Performance Goals**: Pack booking confirmation within 10% of a free booking of the same event type (SC-006). The claim adds one indexed `UPDATE` plus one insert. Pack lookup is two indexed queries. No N+1 across hosts (select with explicit fields, grouped lookups).

**Constraints**: Zero over-redemption under concurrency. Post-booking bookkeeping (emails, audit enrichment, webhooks) is non-blocking. Lookup cannot be used to enumerate emails. All UI strings in `packages/i18n/locales/en/common.json`.

**Scale/Scope**: Instance-wide cross-host event-type search must be paginated and indexed. A purchase has at most 5 members. A pack has at most 100 sessions. Expected packs per host is tens, purchases per pack is thousands at most.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding gates are the repository's `CLAUDE.md` and `agents/rules/*`, checked below.

| Gate (source) | Status | Notes |
|---|---|---|
| Repository pattern; Prisma only in repositories (`data-repository-pattern`, `data-dto-boundaries`) | PASS | Six `Prisma*Repository` classes under `packages/features/session-packs/repositories/`. The atomic claim is a repository method (`claimSessions`) and contains no business rules. Services never import Prisma. |
| No business logic in repositories (`data-repository-methods`) | PASS | Eligibility, expiry, member limits and carry-over rules live in services. |
| DI with moduleLoader (`patterns-dependency-injection`) | PASS | `di/` folder with tokens, modules and containers per service. |
| `select`, never `include` (`data-prefer-select-over-include`) | PASS | All queries use `select`. `credential.key` is never selected outside the existing payment-service construction path. |
| Features must not import `@calcom/trpc` (`architecture-features-modules`) | PASS | tRPC routers in `packages/trpc/server/routers/viewer/packs` and `publicViewer`. Web hooks in `apps/web/modules/session-packs`. |
| Dependency direction `lib → app-store → features → trpc → web` (`architecture-circular-dependencies`) | PASS, needs care | `app-store/_utils/payments/handlePaymentSuccess` (app-store) must call the pack activation (features). That would be an upward import, so activation is registered through a small port in `packages/lib` (`registerPackPaymentHandler`) that `features` fills at wiring time. See research D-7. |
| `ErrorWithCode` outside tRPC (`quality-error-handling`) | PASS | New `ErrorCode` entries for pack failures. |
| Vertical slice (`architecture-vertical-slices`) | PASS | Everything under `packages/features/session-packs/`. |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Lookup groups by purchase id with maps. Recurring claim is one `UPDATE` with `n`, not a loop. |
| DTOs through Zod (`data-dto-boundaries`) | PASS | Zod DTOs in `packages/lib/dto/` (`SessionPackDto`, `PackPurchaseForManageDto`, …). |
| Test coverage ≥ 80% on new code (`testing-coverage-requirements`) | PLANNED | Unit, concurrency, cancel-path matrix and tRPC authorization tests. |
| Translations for all UI strings (FR-037) | PLANNED | One task per UI slice. |
| Schema changes require asking first (`CLAUDE.md` Boundaries) | **DEVIATION, recorded** | The spec mandates new persistent entities, so no non-schema design exists. Nobody is available to approve, so the decision is made here. Migrations are strictly additive (plus dropping `NOT NULL` on `Payment.bookingId`). This is called out for explicit human review before the schema PR merges. |
| PR size ≤ 500 lines / ≤ 10 code files (`CLAUDE.md`) | **DEVIATION, mitigated** | The feature is far larger than one PR. It is delivered as the ordered PR series in "Delivery slicing" below. Each slice is independently mergeable behind the feature flag. |
| Adding dependencies requires asking | PASS | None added. |
| No new webhook triggers / API v2 (spec non-goals) | PASS | The pack identifier is added as an optional payload field only. |

**Post-design re-check**: unchanged. The two deviations remain and are justified above. No unresolved `NEEDS CLARIFICATION`.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file
├── research.md          # Phase 0: decisions with rationale and alternatives
├── data-model.md        # Phase 1: entities, constraints, state machines
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── trpc-procedures.md   # Host, public and manage-code procedures
│   ├── booking-request.md   # Additive fields on booking create + errors
│   ├── routes.md            # Public pages and cron endpoints
│   └── emails.md            # Email templates and triggers
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 6 models, 4 enums, Payment change
└── migrations/<ts>_add_session_packs/migration.sql # tables, CHECK constraints, partial unique indexes
└── migrations/<ts>_seed_session_packs_feature/migration.sql # Feature row "session-packs", enabled=false

packages/lib/
├── dto/                                            # Zod DTOs (pack, purchase, redemption, lookup result)
├── errorCodes.ts                                   # + pack error codes
└── payments/packPaymentPort.ts                     # port used by app-store success handlers

packages/features/session-packs/
├── repositories/   PrismaSessionPackRepository.ts, PrismaPackPurchaseRepository.ts,
│                   PrismaPackMemberRepository.ts, PrismaPackRedemptionRepository.ts,
│                   PrismaPackAuditRepository.ts
├── services/       SessionPackService.ts            # CRUD, archive, duplicate, event-type coverage, consent
│                   PackPurchaseService.ts           # checkout start, activation, manual holder, limit per email, close, adjust
│                   PackRedemptionService.ts         # claim, carry over, return, compensate, reconcile
│                   PackLookupService.ts             # verified lookup for booker + manage page
│                   PackMemberService.ts             # add/remove members
│                   PackEmailProofService.ts         # sign/verify email-proof cookie
│                   PackNotificationService.ts       # purchased / low / expiring emails
├── di/             tokens.ts, *.module.ts, *.container.ts
├── lib/            manageCode.ts, normalizeEmail.ts, constants.ts, packBookingGuard.ts
└── **/*.test.ts, *.integration-test.ts

packages/features/bookings/lib/
├── service/RegularBookingService.ts                # claim before create, skip payment, carry over on reschedule, compensate on failure
├── service/RecurringBookingService.ts              # single claim for N occurrences, cap
├── handleSeats/...                                 # claim per seat, return per seat
├── handleCancelBooking.ts                          # return after cancel
└── handleNewBooking/ (types, schema)               # optional pack fields on the request

packages/features/webhooks/lib/factory/...          # optional packPurchaseId in booking payload

packages/trpc/server/routers/
├── viewer/packs/                                   # host procedures (authed): list, create, update, archive, delete, duplicate,
│                                                   #   holders, addHolder, closePurchase, adjustSessions, searchEventTypes, consent
├── viewer/bookings/requestReschedule.handler.ts    # return session
├── viewer/bookings/confirm.handler.ts              # return session on reject
├── publicViewer/packs/                             # lookupForBooker, verifyEmailProof, startCheckout, getForSalesPage
└── publicViewer/packManage/                        # get, addMember, removeMember, listBookable (manage-code scoped, rate limited)

packages/emails/templates/ + src/templates/         # PackPurchasedEmail, PackRunningLowEmail, PackExpiringEmail; pack block in booking emails

packages/app-store/_utils/payments/handlePaymentSuccess.ts   # dispatch to pack port when payment has packPurchaseId
packages/app-store/{stripepayment,mock-payment-app,...}/lib/PaymentService.ts  # createPackPayment capability

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/        # host area: Packs list/editor, Holders (page.tsx checks permission + flag)
├── app/(booking-page-wrapper)/[user]/packs/[slug]/ # public sales page
├── app/(booking-page-wrapper)/packs/manage/[code]/ # Manage pack page
├── app/api/cron/session-packs/{reconcile,expiry}/route.ts
├── modules/session-packs/                          # views, components, tRPC hooks
├── modules/bookings/components/BookEventForm/      # "Your sessions" panel, button label, price hiding
├── modules/bookings/hooks/useVerifyEmail.ts        # reuse for pack proof
├── modules/users/views/users-public-view.tsx       # "Packs" tab
├── components/booking/BookingListItem.tsx          # "Paid with pack" badge
└── modules/bookings/views/bookings-single-view.tsx # "Paid with <pack> · N left"

packages/i18n/locales/en/common.json                # all strings
```

**Structure Decision**: One vertical slice, `packages/features/session-packs`, owns domain logic, repositories and services. tRPC routers live in `packages/trpc`, and React/tRPC hooks and pages live in `apps/web` (`architecture-features-modules`). Booking-flow integration is limited to narrow, optional hook points in the existing booking services, to keep risk to non-pack bookings near zero.

### Delivery slicing (PR series, each ≤ ~500 lines / ≤ 10 code files, all behind `session-packs`)

1. Schema, migrations, feature flag seed, DTOs and error codes.
2. Repositories, DI wiring and `PackRedemptionService` (claim, return, carry over, reconcile) with concurrency tests.
3. `SessionPackService` and host tRPC procedures (CRUD, event-type search, consent).
4. Host UI: Packs list, editor, "Valid for" picker.
5. Purchase: payment port, `Payment` change, Stripe and mock adapters, sales page and activation, manual holder, purchased email.
6. Email-proof service, public lookup procedure and rate limits.
7. Booker UI: "Your sessions" panel, price hiding, embed.
8. Booking-service integration: claim before create, skip payment, compensation.
9. Cancel, reject, request-reschedule and reschedule carry-over integration, plus the reconciliation cron.
10. Recurring and seated bookings.
11. Manage pack page and members.
12. Holders view, close, adjust, audit.
13. Emails: low balance, expiring cron, pack block in booking emails.
14. Profile "Packs" tab, "Paid with pack" labels, webhook payload field, metrics queries.
15. Remaining payment apps (PayPal, Alby, HitPay, BTCPay) if not already covered by the shared capability.
