---
description: "Implementation tasks for Session Packs"
---

# Tasks: Session Packs

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/session-packs.md) and [quickstart](quickstart.md). Paths are repository-relative and include proposed new files.

## Phase 1: Setup

Establish the rollout boundary in the existing workspace.

- [X] T001 Register the instance-admin session-packs flag in `packages/features/flags/config.ts` and seed the beta default off through the existing feature administration mechanism. Preserve explicit instance overrides.

## Phase 2: Foundational prerequisites

Complete the additive storage and shared authorization/transaction primitives before story integration. Field names below identify the fields described in the named rows of data-model.md.

- [X] T002 Model the owner catalogue with its uniqueness, deletion rules and sale terms in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `SessionPack.id`, `SessionPack.owner`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.paymentApp`, `SessionPack.credential`, `SessionPack.validity`, `SessionPack.perEmailLimit`, `SessionPack.publicationState`, `SessionPack.createdAt`, `SessionPack.updatedAt`.
- [X] T003 Model the indexed coverage join and its composite uniqueness in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackCoverage.pack`, `PackCoverage.eventTypeId`.
- [X] T004 Model entitlement snapshots, private references, accounting and discovery indexes in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackPurchase.id`, `PackPurchase.pack`, `PackPurchase.buyerName`, `PackPurchase.buyerAddress`, `PackPurchase.buyerKey`, `PackPurchase.source`, `PackPurchase.managementCodeDigest`, `PackPurchase.soldTitle`, `PackPurchase.soldDescription`, `PackPurchase.quantity`, `PackPurchase.amount`, `PackPurchase.currency`, `PackPurchase.validity`, `PackPurchase.seller`, `PackPurchase.app`, `PackPurchase.limit`, `PackPurchase.createdAt`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.status`, `PackPurchase.adjustmentTotal`, `PackPurchase.committedUnits`, `PackPurchase.reservedUnits`.
- [X] T005 Model retryable settlements and both uniqueness scopes in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackPaymentAttempt.purchase`, `PackPaymentAttempt.provider`, `PackPaymentAttempt.sellerAccountReference`, `PackPaymentAttempt.amount`, `PackPaymentAttempt.currency`, `PackPaymentAttempt.checkoutRequestId`, `PackPaymentAttempt.providerCheckoutReference`, `PackPaymentAttempt.providerTransactionReference`, `PackPaymentAttempt.settlementState`, `PackPaymentAttempt.lastCheckedTime`.
- [X] T006 Model the indexed membership relationship in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackMember.purchase`, `PackMember.displayName`, `PackMember.address`, `PackMember.key`, `PackMember.addedTimestamp`.
- [X] T007 Model retryable series allocations and occurrence outcomes in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackReservation.purchase`, `PackReservation.verifiedPrincipal`, `PackReservation.requestId`, `PackReservation.event`, `PackReservation.seatOccurrenceAllocation`, `PackReservation.remainingReservedUnits`, `PackReservation.deadline`, `PackReservation.state`, `PackReservation.occurrenceIdentity`, `PackReservation.occurrenceResult`.
- [X] T008 Model per-unit redemptions retaining history and display snapshots across moves/deletions in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackClaim.lineageId`, `PackClaim.purchase`, `PackClaim.originalOperation`, `PackClaim.occurrenceIdentity`, `PackClaim.seatIdentity`, `PackClaim.bookingUid`, `PackClaim.seatReferenceUid`, `PackClaim.currentState`, `PackClaim.predecessor`, `PackClaim.timestamps`, `PackClaim.balanceAfterAcceptance`.
- [X] T009 Model immutable transition records with indexed purchase history in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackAudit.operationKey`, `PackAudit.action`, `PackAudit.time`, `PackAudit.actorKind`, `PackAudit.actorReference`, `PackAudit.purchase`, `PackAudit.booking`, `PackAudit.seat`, `PackAudit.beforeCommittedUsage`, `PackAudit.afterCommittedUsage`, `PackAudit.beforeAllowance`, `PackAudit.afterAllowance`, `PackAudit.adjustmentNote`.
- [X] T010 Persist uniquely addressed durable delivery records and index unfinished work in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `PackAudit.type`, `PackAudit.operation`, `PackAudit.recipient`, `PackAudit.attempts`, `PackAudit.completionMarker`.
- [X] T011 Persist historical coverage, activation and expiry facts for scoped reporting in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) fields `Reporting facts.definitionCreation`, `Reporting facts.activatedSales`, `Reporting facts.firstFundedBookingTime`, `Reporting facts.distinctCoveredBookingIds`, `Reporting facts.funded`, `Reporting facts.unusedUnitsAtExpiry`.
- [X] T012 Generate and inspect the additive SQL in `packages/prisma/migrations/20261225000000_session_packs/migration.sql`, enforce database checks and unique indexes, apply to a disposable existing database, then regenerate Prisma clients without converting bookings.
- [X] T013 [P] Implement stable operation retries, lock ordering, authoritative available-unit calculation and atomic transition/outbox append in `packages/features/session-packs/transactions.ts` per data-model.md. Keep external I/O outside transactions.
- [X] T014 [P] Implement generic rate-limited discovery and purpose-bound email proof in `packages/features/session-packs/identity.ts` plus challenge, email-link verification and exchange procedures in `packages/trpc/server/routers/sessionPacksIdentity.ts`. Accept verified sessions or existing verification; support an expiring single-use account-free browser challenge in cookie-restricted embeds.

## Phase 3: US1 — Sell a practice-wide pass (P1, MVP)

**Goal and independent test**: A non-teaching owner publishes six instructors’ classes, sells ten sessions through their own account, and archives the offer. Follow the receipt to the active purchase and verify archive stops only new sales.

- [X] T015 [P] [US1] Cover owner/public catalogue, changed terms, limit races and callback replay in `packages/features/session-packs/session-packs-sales.integration-test.ts` using separate PostgreSQL connections and all registered payment app contract fixtures.
- [X] T016 [P] [US1] Implement owner-scoped CRUD, duplicate, archive, publish, restricted delete and paginated instance-wide visible class search by host/name/title in `packages/features/session-packs/catalogue.ts`. Validate all FR-002 sale terms, seller installation, coverage and currency on the server, serializing coverage and state changes.
- [X] T017 [US1] Expose guarded owner catalogue operations and public saleable listings in `packages/trpc/server/routers/sessionPacks.ts`; register the router and translate service errors at the boundary.
- [X] T018 [US1] Build the gated owner Packs editor in `apps/web/app/(use-page-wrapper)/packs/page.tsx` and entry in `apps/web/modules/shell/navigation/Navigation.tsx`. Reuse the class picker, gate on flag and installed app, and expose all catalogue actions.
- [X] T019 [US1] Define the sibling checkout/recover/verify contract in `packages/types/PaymentService.d.ts` using a persisted attempt, seller account and supported currency denominations.
- [X] T020 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/stripepayment/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T021 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/paypal/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T022 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/hitpay/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T023 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/btcpayserver/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T024 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/alby/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T025 [P] [US1] Implement the pack checkout, recovery and authenticated settlement contract in `packages/app-store/mock-payment-app/lib/PaymentService.ts` and connect its provider-specific confirmation path while preserving booking payment handling.
- [X] T026 [US1] Implement locked sale allocation, immutable snapshots, normalized email limit accounting shared with offline grants, and idempotent activation/expiry in `packages/features/session-packs/purchases.ts`. Reserve pending slots and count all previously activated sales.
- [X] T027 [US1] Wire checkout and status into `packages/trpc/server/routers/sessionPacks.ts` via `packages/features/session-packs/checkout.ts`. Reconfirm changed terms, call the seller provider after commit, verify amount/currency/account/attempt, reconcile uncertain or abandoned attempts through tasker, and settle pre-archive sales once.
- [X] T028 [US1] Add the profile Packs tab at `apps/web/app/(booking-page-wrapper)/[user]/page.tsx` and grouped instructor sale page at `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` with terms, avatars, buyer form, provider redirect and pending state.
- [X] T029 [US1] Deliver one activation email with sold title, quantity, expiry and protected management URL via `packages/emails/templates/session-pack-receipt.ts` and the durable worker in `packages/features/tasker/tasks/sessionPackDelivery.ts`; recover missed work in purchase sequence.
- [X] T030 [US1] Implement the verified purchase page at `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` and private read procedure in `packages/trpc/server/routers/sessionPacks.ts` with role-checked balance, members, expiry, paginated history, permission-filtered booking links and covered events carrying purchase preselection. Prevent shared caching and code leakage via logs/referrers.

## Phase 4: US2 — Spend a session when booking (P1)

**Goal and independent test**: Seed two eligible purchases. Book separately through web and embed, switch purchases or pay normally, and race two connections for one remaining unit. Exactly one funded booking succeeds.

- [X] T031 [P] [US2] Exercise competing claims, rollback, paused workers, duplicate submits, seat isolation and ordinary paid booking regression in `packages/features/session-packs/session-packs-spend.integration-test.ts` with real PostgreSQL.
- [X] T032 [P] [US2] Cover verified discovery, email changes during lookup, selection, preselection and ordinary checkout on web and cookie-restricted embed in `apps/web/playwright/session-packs-booker.e2e.ts`.
- [X] T033 [US2] Implement verified buyer/current-member discovery and submission eligibility in `packages/features/session-packs/eligibility.ts` and expose through `packages/trpc/server/routers/sessionPacks.ts`. Project contract fields and authorized upcoming links, covering first, eligible by expiry (null last), age then ID. Recheck current coverage, principal, state, expiry and balance under lock at submit.
- [X] T034 [US2] Wire optional purchase, verified primary booker and retry key through the shared booking input/service into `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Atomically commit units, booking, funded receipt, coverage facts and durable work, including ordinary covered bookings in the reporting denominator. Preserve event checks and suppress provider payment only for accepted funding.
- [X] T035 [US2] Apply the same transaction and idempotency rules to each added seat in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`; scope receipt and purchase reference to the funded seat.
- [X] T036 [US2] Connect verified discovery and submit to `apps/web/modules/bookings/components/Booker.tsx` for web and embed. Show Your sessions, balances and upcoming appointments; honor eligible preselection, clear stale details on email change, replace price/payment while selected and preserve form state on the specified refusal.
- [X] T037 [US2] Render funded title and post-acceptance balance on `apps/web/app/(booking-page-wrapper)/booking-successful/[uid]/page.tsx` and in attendee/organizer emails via `packages/emails/templates/session-pack-booking.ts`. Resolve links for authorized recipients only; preserve guest participation details.
- [X] T038 [US2] Label funded bookings/seats and identify the selling owner in `apps/web/components/booking/BookingListItem.tsx`; enrich existing booking-created notifications using the funded receipt from `packages/features/bookings/lib/handleNewBooking/createBooking.ts` with scoped purchase references only.

## Phase 5: US3 — Move or cancel a paid appointment (P1)

**Goal and independent test**: Move a seeded funded booking twice, cancel the replacement, replay the request and reconcile the lineage. Repeat a host request to reschedule followed by a fresh booking.

- [X] T039 [P] [US3] Cover failed moves, double moves, delayed work, rejection, cancellation at the start boundary, host requests and mixed-funded seats in `packages/features/session-packs/session-packs-lifecycle.integration-test.ts`.
- [X] T040 [P] [US3] Implement atomic carry-over and single outstanding-unit return operations in `packages/features/session-packs/lifecycle.ts`. Retain linked history, audit actors, and original funding on failed moves; allow returns to expired/closed purchases without reactivation.
- [X] T041 [US3] Wire ordinary replacements and seat moves into `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts`; bypass generic source return on a successful move.
- [X] T042 [US3] Wire host/attendee cancellations, seat removal, rejection and host reschedule requests through `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`. Preserve ordinary permissions, return affected units once and require a fresh claim on subsequent rebooking.

## Phase 6: US4 — Share a lesson block and book a series (P2)

**Goal and independent test**: Give a family member access to three sessions, book up to three weekly single seats, then remove the member. Verify loss of access, preserved appointments and guest isolation.

- [X] T043 [P] [US4] Cover member limits, case variants, revocation and concurrent partial-series retries/recovery in `packages/features/session-packs/session-packs-sharing.integration-test.ts`.
- [X] T044 [P] [US4] Implement locked buyer-only membership mutations in `packages/features/session-packs/membership.ts` and expose via `packages/trpc/server/routers/sessionPacks.ts` with immediate revocation and no invitation mail.
- [X] T045 [US4] Add buyer-only name/email member controls to `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`; recheck current role for each action.
- [X] T046 [US4] Reserve seats times occurrences and convert allocations inside each successful booking transaction from `packages/features/bookings/lib/service/RecurringBookingService.ts`; persist partial results, revalidate at acceptance, release unused units and fence late work on expiry via `packages/features/tasker/tasks/sessionPackReservations.ts`.
- [X] T047 [US4] Limit series choices by selected seats and available units in `apps/web/modules/bookings/components/Booker.tsx`; retain the management-page selection and display confirmed occurrences when only part of a series succeeds.

## Phase 7: US5 — Reconcile offline sales and balances (P2)

**Goal and independent test**: Record a bank transfer, adjust the allowance with a note, close the purchase and inspect its history. Verify that a covered instructor cannot inspect Holders and a closed pass cannot fund bookings.

- [X] T048 [P] [US5] Cover competing online/offline grants, adjustment underflow including reservations, close retries and owner-only access in `packages/features/session-packs/session-packs-holders.integration-test.ts`.
- [X] T049 [P] [US5] Implement owner-scoped paginated holder reads, immediate offline activation using the shared sale allocator, noted signed adjustments and idempotent closure in `packages/features/session-packs/holders.ts`, recording before/after audit values.
- [X] T050 [US5] Expose guarded Holders procedures in `packages/trpc/server/routers/sessionPacks.ts` and build `apps/web/app/(use-page-wrapper)/packs/holders/page.tsx` with page-level authorization, add/adjust/close actions, buyer/member identity, expiry, status, usage and linked redemption history.

## Phase 8: Polish and cross-cutting concerns

Complete rollout and verification after story integration.

- [X] T051 [P] Schedule deduplicated buyer reminders in `packages/features/tasker/tasks/sessionPackReminders.ts` on committed transition to one and seven days before expiry; recheck eligibility at delivery per contract.
- [X] T052 [P] Implement all five metrics with owner/admin scopes in `packages/features/session-packs/reporting.ts` and expose via `packages/trpc/server/routers/sessionPacks.ts`. Use historical coverage, distinct booking IDs, first spend after activation, and cutoff-time unused units; verify against quickstart fixtures.
- [X] T053 Add English translations for all new UI, email, feature flag and error strings in `packages/i18n/locales/en/common.json` and use their keys at each call site.
- [X] T054 Reconcile outstanding claims against totals and monitor pending payment age, undelivered work and retry failures in `packages/features/tasker/tasks/sessionPackReconciliation.ts`; recover missed work idempotently.
- [ ] T055 Run the scenarios and targeted suites in `specs/001-session-packs/quickstart.md`, Biome and workspace type checks. Record SC-001–005 outcomes, including timed publication and unaided web/embed completions, before GA.
- [ ] T056 Verify disable/re-enable behavior via `packages/features/flags/config.ts`: gate new discovery, sales and spend while servicing settlement, history, returns and moves. Enable design partners for beta; at approved GA apply the on default only to instances without explicit overrides.

## Verification and rollout status

All implementation work through T054 is in the working tree. The shared Booker reserves one unit per selected place per occurrence. Each extra place belongs to the verified primary booker and has its own ordinary seat reference. Guest invitations confer no entitlement. PostgreSQL triggers cover booking changes from all existing writers in the same transaction.

T055's local checks and recorded SC outcomes are in [quickstart.md](quickstart.md). Unaided design-partner acceptance and production-provider sandbox walkthroughs remain external. T056's disable/re-enable behavior is covered locally. Design-partner deployment and approved GA enablement remain pending.

## Dependencies and execution order

Setup → foundation → US1 (sale MVP) → US2 (single-booking funding) → US3 (lifecycle). US4 builds on US2 for member and series booking. US5 can start after US1 using its sale allocator and seeded redemptions. Integrate all five before final validation. Serialize edits to the shared tRPC router, Booker and Prisma schema. Enable production redemption only after lifecycle integration.

## Parallel execution examples

After the foundation, US1 catalogue fixtures and service can proceed together; once the checkout interface lands, each provider adapter can proceed independently. For US2, run PostgreSQL and browser fixture development in parallel. For US3, US4 and US5 respectively, pair the lifecycle, sharing or Holders test task with its adjacent service task. Write assertions against the contract first and verify they fail before wiring the implementation.

## Implementation strategy

Demo US1 with a real sandbox sale and receipt before adding booking funding. Validate each subsequent phase with its seeded independent test. Deliver schema, services, individual adapters and UI in reviewable slices under the repository PR limits. Obtain schema and multi-package implementation approval per plan.md. Keep API v2, Platform atoms, external calendar text and webhook triggers within the existing launch scope.
