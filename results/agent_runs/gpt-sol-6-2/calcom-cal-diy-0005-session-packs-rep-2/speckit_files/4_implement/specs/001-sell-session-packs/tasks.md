---
description: "Implementation tasks for Session Packs"
---

# Tasks for Session Packs

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

Tasks marked [P] can run alongside the tasks identified in the parallel examples once their prerequisites are complete. File names for new modules are proposed implementation paths. The field citations use camelCase names for the descriptive fields in the data model.

## Phase 1 — Setup

- [X] T001 Add the beta-off instance flag in `packages/features/flags/config.ts` and expose it through the existing Admin Features controls. Preserve explicit instance overrides and keep existing callbacks, reconciliation and lifecycle processing available for in-flight work when new sales and spending are disabled (FR-018).

## Phase 2 — Foundational

- [X] T002 Add catalog and checkout persistence to `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_session_packs/migration.sql`. Implement [data-model.md](data-model.md) fields `SessionPack.id`, `SessionPack.ownerId`, `SessionPack.slug`, `SessionPack.title`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentConnectionId`, `SessionPack.perEmailLimit`, `SessionPack.state`, `SessionPack.createdAt`, `SessionPack.updatedAt`, `PackCoverage.packId`, `PackCoverage.eventTypeId`, `PackBuyerGuard.packId`, `PackBuyerGuard.normalizedEmail`, `PackPurchase.packId`, `PackPurchase.buyerName`, `PackPurchase.normalizedEmail`, `PackPurchase.source`, `PackPurchase.sessionCount`, `PackPurchase.validityDays`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.status`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.adjustmentTotal`, `PackCheckoutAttempt.purchaseId`, `PackCheckoutAttempt.provider`, `PackCheckoutAttempt.sellerAccountId`, `PackCheckoutAttempt.providerObjectId`, `PackCheckoutAttempt.idempotencyKey`, `PackCheckoutAttempt.outcome`, `PackCheckoutAttempt.createdAt` and `PackCheckoutAttempt.updatedAt`.
- [X] T003 Extend `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_session_packs/migration.sql` with access, allocation, audit and work records, canonical indexes and constraints, partial uniqueness for current bindings and additive booking relations. Implement [data-model.md](data-model.md) fields `PackMember.purchaseId`, `PackMember.name`, `PackMember.normalizedEmail`, `PackMember.activatedAt`, `PackMember.revokedAt`, `PackAccess.normalizedEmail`, `PackAccess.purchaseId`, `PackAccess.buyerBinding`, `PackAccess.memberId`, `PackAccess.tokenDigest`, `PackAccess.scope`, `PackAccess.expiresAt`, `PackAccess.consumedAt`, `PackAccess.revokedAt`, `PackBookingAttempt.purchaseId`, `PackBookingAttempt.requestId`, `PackBookingAttempt.principal`, `PackBookingAttempt.fingerprint`, `PackBookingAttempt.quantity`, `PackBookingAttempt.lease`, `PackBookingAttempt.outcome`, `PackAllocation.attemptId`, `PackAllocation.ordinal`, `PackAllocation.bookingId`, `PackAllocation.bookingSeatId`, `PackAllocation.acceptedAt`, `PackAllocation.returnedAt`, `PackAllocation.finalizationState`, `PackAuditEntry.purchaseId`, `PackAuditEntry.actorType`, `PackAuditEntry.actorId`, `PackAuditEntry.action`, `PackAuditEntry.oldBookingId`, `PackAuditEntry.newBookingId`, `PackAuditEntry.seatId`, `PackAuditEntry.usedBefore`, `PackAuditEntry.usedAfter`, `PackAuditEntry.note`, `PackAuditEntry.transitionKey`, `PackAuditEntry.createdAt`, `PackWork.kind`, `PackWork.dedupeKey`, `PackWork.domainReferences`, `PackWork.dueAt`, `PackWork.claimLease`, `PackWork.attempts` and `PackWork.deliveryOutcome`. Regenerate Prisma types without backfilling existing bookings.
- [X] T004 Implement selected-field persistence and lock primitives in `packages/features/session-packs/repositories/packRepository.ts` and shared normalization, purchased terms, expiry and balance calculations in `packages/features/session-packs/lib/terms.ts`. Document and enforce a consistent booking/seat and purchase lock order and pack-before-buyer-guard ordering.
- [X] T005 Add transaction-scoped audit and work intents and lease-based work claims in `packages/features/session-packs/services/work.ts`. Connect Tasker and periodic database reconciliation in `packages/features/tasker/api/cron.ts`, dispatching work IDs and allowing retries after process exits.

## Phase 3 — US1 Publish and sell a pack (P1)

**Goal** — Hosts can publish a prepaid offer and buyers can pay through the seller's installed payment app.

**Independent test** — Publish a pack covering a paid event. Complete sandbox checkout, replay the callback and verify one activation and email. Archive the pack and verify public sales stop while a checkout admitted before archive can still activate.

### Tests

- [X] T006 [P] [US1] Write catalog, public profile and sales-page contract tests covering owner permissions, draft duplication, archive visibility and pending-purchase deletion protection in `packages/features/session-packs/tests/catalog.test.ts`.
- [X] T007 [P] [US1] Write checkout start, receipt and callback contract tests for concurrent normalized-email limits, seller/amount/currency/reference mismatch, terminal unpaid release, callback replay and archive during checkout in `packages/features/session-packs/tests/checkout.integration-test.ts`.

### Implementation

- [ ] T008 [P] [US1] Define installed seller checkout capabilities, hosted checkout idempotency and authoritative settlement/cancel/expiry verification in `packages/app-store/session-packs/adapter.ts`. Implement and sandbox-qualify Stripe Connect in `packages/app-store/stripepayment/lib/sessionPackCheckout.ts`. Keep seller credentials server-side.
- [X] T009 [P] [US1] Implement the rate-limited email challenge, normalized-address proof and digest-only recipient-scoped Manage pack credentials in `packages/features/session-packs/services/access.ts`. Support valid prior proof, single-use challenges and live membership rechecks. This supplies buyer access issuance for purchase confirmation and verification primitives for US2 and US4.
- [X] T010 [US1] Implement owner list/create/edit/publish/duplicate/archive/delete and shared public visibility validation in `packages/features/session-packs/services/catalog.ts` and `packages/trpc/server/routers/viewer/sessionPacks.ts`. Start with owner events, validate installed adapter and coverage at publish, and serialize archive and deletion against admissions.
- [X] T011 [US1] Implement checkout admission, retry and activation in `packages/features/session-packs/services/checkout.ts`, public checkout procedures in `packages/trpc/server/routers/viewer/sessionPackCheckout.ts` and dedicated callbacks in `apps/web/app/api/session-packs/[provider]/route.ts`. Reuse outstanding checkout places, count active and closed purchases toward the lifetime limit, reconcile unknown provider outcomes and release only confirmed terminal unpaid places. Snapshot terms, activate once from verified payment, and persist purchase/activation audit and confirmation intent.
- [X] T012 [P] [US1] Implement acknowledgement-aware delivery in `packages/features/session-packs/services/delivery.ts` and buyer confirmation in `packages/emails/templates/session-pack-purchased.tsx`. Include purchased terms and recipient Manage pack access. Use durable delivery identity and quarantine ambiguous SMTP acceptance for reconciliation.
- [ ] T013 [P] [US1] Qualify Alby, BTCPay Server, HitPay and PayPal in `packages/app-store/session-packs/installedAdapters.ts` against the checkout adapter and sandbox scenarios. Verify seller settlement, callbacks or authoritative status, idempotency and safe expiry for each. Surface unavailable checkout for an installed app until its adapter is qualified.
- [X] T014 [US1] Wire catalog and checkout routers in `packages/trpc/server/routers/_app.ts`. Add the owner Packs page and navigation in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` and `apps/web/modules/shell/navigation/Navigation.tsx`, with server-side owner checks, installed-payment eligibility, familiar event picker and translated editor actions.
- [X] T015 [US1] Show the published Packs tab and suppress the single-event redirect when appropriate in `apps/web/server/lib/[user]/getServerSideProps.ts` and `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`. Build grouped coverage, terms, buyer details and receipt-scoped payment status in `apps/web/app/(booking-page-wrapper)/[user]/packs/[packSlug]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[packSlug]/result/page.tsx`.
- [X] T016 [US1] Deliver a buyer-scoped Manage pack landing page with read-only terms and balance in `apps/web/app/packs/m/[code]/page.tsx`. Exchange the credential for scoped access and remove it from navigation. US4 extends this page with shared management.

## Phase 4 — US2 Book a prepaid session (P1)

**Goal** — A verified buyer or member can spend a session from web or embed with reliable capacity accounting.

**Independent test** — Seed eligible purchases for a verified address. Book a paid event in both surfaces, verify default selection and opt-out, and exercise a stale selection and a 100-way race for one unit.

### Tests

- [X] T017 [P] [US2] Write challenge, verified lookup and web/embed payload contract tests for pre-proof privacy, stale proof, member revocation, ordering, generic rejection and ordinary payment fallback in `packages/features/session-packs/tests/booker.test.ts`.
- [X] T018 [P] [US2] Write PostgreSQL tests in `packages/features/session-packs/tests/capacity.integration-test.ts` for 100 attempts yielding one acceptance, replay, fenced takeover, lost finalization, pre-creation quantity rejection and mixed-payment seats.

### Implementation

- [X] T019 [P] [US2] Implement verified lookup, covered-first ordering and authorized upcoming booking summaries in `packages/features/session-packs/services/entitlements.ts` and challenge/lookup procedures in `packages/trpc/server/routers/viewer/sessionPackAccess.ts`. Return uniform challenge acknowledgement, withhold records before proof and apply dated-first, expiry then oldest-purchase ordering.
- [X] T020 [P] [US2] Implement full-quantity holds, fingerprinted replays, fenced admission/release, and transaction-bound acceptance in `packages/features/session-packs/services/capacity.ts`. Check proof, active membership, status, expiry, coverage and balance under lock. Persist immutable audit facts and finalization work, reconcile abandoned holds and count accepted units immediately.
- [X] T021 [US2] Add pack proof, purchase ID and stable request ID to booking inputs in `packages/features/bookings/lib/handleNewBooking/types.ts` and wire outcome replay and admission in `packages/features/bookings/lib/service/RegularBookingService.ts`. Preserve standard validation and use the contract rejection message. Bypass payment for accepted units and bind allocations atomically in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. Return paid attribution and remaining balance, including per-seat attribution for mixed payments.
- [X] T022 [US2] Register access procedures in `packages/trpc/server/routers/_app.ts` and implement verified Your sessions, selection/opt-out and paid confirmation in `apps/web/modules/bookings/components/BookerWebWrapper.tsx` and `apps/web/modules/bookings/hooks/useBookings.ts`. Reset proof and choices on normalized identity change, refresh on event/quantity changes or rejection, and omit event price and the payment step while a pack is selected.
- [X] T023 [US2] Render pack title and updated balance in recipient booking emails in `packages/emails/templates/session-pack-booking-details.tsx` and wire it through `packages/emails/email-manager.ts`. Issue recipient-scoped links only for independently authorized attendees. Attach optional `packPurchaseId` to existing booking-created payloads through `packages/features/webhooks/lib/tasker/trigger/config.ts` and the booking producer, including the affected seat where applicable.

## Phase 5 — US3 Sell a practice-wide pack (P2)

**Goal** — Coordinators manage live coverage across practitioners while practitioners retain control of their own bookings.

**Independent test** — Use a coordinator without events and six practitioners with public events. Exclude hidden events, add coverage after purchase and spend the same purchase across all six practitioners. Verify each sees and can manage their own booking.

### Tests

- [X] T024 [P] [US3] Write bounded cross-host coverage search and live coverage contract tests in `packages/features/session-packs/tests/practice-coverage.integration-test.ts`, including name, username and title searches, hidden events, coverage addition/removal and holder isolation.

### Implementation

- [X] T025 [US3] Share profile predicates from `packages/features/eventtypes/lib/getEventTypesPublic.ts` with the bounded search and mutation validation in `packages/features/session-packs/services/catalog.ts` and `packages/trpc/server/routers/viewer/sessionPacks.ts`. Allow profile-visible events with concrete personal owners across the instance and apply coverage edits immediately to new spending.
- [X] T026 [P] [US3] Add Paid with pack to practitioner booking and seat views in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx` and its booking presentation, preserving existing booking controls and exposing only booking attribution.
- [X] T027 [US3] Connect cross-practitioner search and selection in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` using `packages/features/troubleshooter/components/EventTypeSelectComponent.tsx` as the picker baseline. Verify sales pages group the current covered events by host.

## Phase 6 — US4 Share and manage a purchase (P2)

**Goal** — Owners manage offline sales and balances, and buyers share their available sessions.

**Independent test** — Activate an offline purchase, add and verify a member, book with that member, audit a noted adjustment and close the purchase. Confirm membership changes send no mail and spending stops after closure.

### Tests

- [X] T028 [P] [US4] Write owner Holders contracts for manual activation, limit enforcement, ownership, adjustment under holds, closure and retry-safe audit in `packages/features/session-packs/tests/holders.integration-test.ts`.
- [X] T029 [P] [US4] Write Manage pack contracts for buyer/member roles, token exchange, duplicate and buyer email exclusion, six-member rejection, remove/re-add revocation, booking-link authorization and silent membership changes in `packages/features/session-packs/tests/manage-access.test.ts`.

### Implementation

- [X] T030 [P] [US4] Implement owner holder listing and inspection, offline activation, noted adjustments and closure in `packages/features/session-packs/services/holders.ts` and `packages/trpc/server/routers/viewer/sessionPackHolders.ts`. Reuse purchase admission and activation intents, paginate selected holder data, and serialize idempotent adjustments and closure with spending.
- [X] T031 [P] [US4] Implement buyer-only membership updates under purchase lock and scoped buyer/member management with authorized booking history in `packages/features/session-packs/services/membership.ts` and `packages/trpc/server/routers/viewer/sessionPackManage.ts`. Recheck membership on every access, give re-added members fresh bindings and preserve existing booking permissions.
- [X] T032 [US4] Register holder and manage procedures in `packages/trpc/server/routers/_app.ts`. Build owner inspection and offline sale, adjustment and closure actions in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/holders/page.tsx`. Extend `apps/web/app/packs/m/[code]/page.tsx` with member editing, expiry, past/upcoming sessions and covered events linking to Booker with proof-required purchase hints.

## Phase 7 — US5 Move, cancel or repeat sessions (P2)

**Goal** — Recurrence, direct replacements and cancellations respect the original pack debit and booking history.

**Independent test** — Book three occurrences from a seeded balance. Directly move one, cancel one and request reschedule for another. Replay lifecycle requests and verify balances, historical bindings and expiry behavior.

### Tests

- [X] T033 [P] [US5] Write recurring payload and PostgreSQL lifecycle tests for full-series admission, partial creation, replay, mixed seats, range cancellation, cancellation through start time and returns after expiry/closure in `packages/features/session-packs/tests/lifecycle.integration-test.ts`.
- [X] T034 [P] [US5] Cover host Request reschedule and direct replacement, including superseded bindings, paid booking and seat transfers, expiry and unchanged spend, in `packages/features/bookings/lib/handleNewBooking/test/pack-reschedule.test.ts`.

### Implementation

- [X] T035 [P] [US5] Implement full-series reservation before occurrence creation, including round-robin, per-occurrence acceptance, replay and partial-failure release in `packages/features/bookings/lib/service/RecurringBookingService.ts`. Cap the picker at remaining sessions in `apps/web/modules/bookings/components/BookerWebWrapper.tsx`.
- [X] T036 [P] [US5] Implement the shared current-binding lifecycle service in `packages/features/session-packs/services/lifecycle.ts`. Record idempotent returns and carry-over facts at persisted transitions, including exact used counts and booking/seat history. Keep expiry and closure independent of existing booking validity.
- [X] T037 [US5] Wire returns into single and range cancellation in `packages/features/bookings/lib/handleCancelBooking.ts`, seat cancellation in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` and host requests in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`. Exercise equivalent entry points and ensure only the current binding can return.
- [X] T038 [US5] Transfer current allocations and paid status atomically at direct replacement in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts`, including attendee and owner seat branches. Preserve the original debit even after expiry, closure or coverage removal.

## Phase 8 — Polish and cross-cutting verification

- [X] T039 [P] Write controlled-clock and delivery fault tests for low balance, expiry, replay and acknowledgement loss in `packages/features/session-packs/tests/reminders.integration-test.ts`.
- [X] T040 [P] Implement reporting in `packages/features/session-packs/services/reporting.ts` for created packs, purchases per pack, seat-consistent pack adoption using coverage at booking time, activation-to-first acceptance and unused committed units at expiry. Keep analytics free of holder emails and verify against fixtures in `packages/features/session-packs/tests/reporting.test.ts`.
- [X] T041 Implement low-balance and seven-day expiry work in `packages/features/session-packs/services/reminders.ts` and `packages/emails/templates/session-pack-reminder.tsx`. Qualify from committed consumption and active expiry schedules, recheck at delivery, deduplicate, and reuse acknowledgement-aware delivery.
- [X] T042 [P] Complete English translations for owner, profile, checkout, Manage pack, Booker and practitioner copy in `packages/i18n/locales/en/common.json`.
- [ ] T043 Exercise targeted web and embed journeys in `apps/web/playwright/session-packs.e2e.ts` and run the sandbox, database, delivery recovery and regression scenarios in `specs/001-sell-session-packs/quickstart.md`. Run targeted tests, Biome and `yarn type-check:ci --force`. Follow repository approval requirements for E2E runs.
- [ ] T044 Record beta usability results and separate the v6.5 GA switch in `specs/001-sell-session-packs/quickstart.md` and `packages/features/flags/config.ts`. Change the default at GA after validation while retaining stored overrides.

## Dependencies and execution order

Setup → Foundation → US1 → US2. With US2 complete, US3, US4 and US5 can be validated independently. US2 can validate with seeded purchases before checkout is ready once foundation and T009 are complete. US3 can validate coverage changes with seeded active purchases. US4 and US5 can validate against US2 without US3. Coordinate shared router, catalog and Booker edits before merging. Finish cross-cutting verification after all desired stories integrate. Provider certification, mail recovery and usability measurement gate full rollout.

### Parallel examples

- **US1** — T006 and T007 cover separate contracts. T008 and T009 can proceed together after the story tests are drafted. After T008, provider qualification T013 and confirmation delivery T012 can proceed together.
- **US2** — T017 and T018 cover separate contracts. T019 and T020 can proceed together after access primitives and story test drafts are ready.
- **US3** — After T024 is drafted and the US2 booking attribution exists, T026 can proceed alongside T025. T027 follows T025.
- **US4** — T028 and T029 can be drafted together. T030 and T031 can proceed together once checkout admission and access primitives are available. Register and integrate the routers in T032.
- **US5** — T033 and T034 can be drafted together. T035 and T036 can proceed together after the capacity baseline. T037 and T038 follow T036.

## Implementation strategy

Deliver US1 first as the sales MVP, including a usable buyer confirmation destination. Add US2 for the first end-to-end purchase-to-booking release. Add practice-wide coverage, shared management and booking lifecycle as separately validated P2 increments. Submit reviewable dependency-ordered changes for schema, services, and UI/integration within repository review limits. Use the quickstart acceptance scenarios at each increment.


## Outstanding validation

- T008 has an implemented Stripe Connect adapter and verified settlement fixtures. Seller sandbox qualification remains open.
- T013 requires sandbox qualification of Alby, BTCPay Server, HitPay, and PayPal. The installed connections remain visible as unavailable for pack checkout.
- T043 passed the targeted web and embed Playwright journey and the local database, type-check, and delivery-fault checks. The provider sandbox scenarios remain open.
- T044 requires beta design-partner measurements before enabling the v6.5 GA default.
