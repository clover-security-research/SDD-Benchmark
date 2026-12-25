# Tasks: Session Packs

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/session-packs.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within the indicated wave. Run each story's contract and acceptance checks against isolated fixtures before implementation to establish failures, then repeat at its checkpoint. Field citations use camelCase for descriptive table cells, with snapshot suffixes for purchased terms and Id for foreign keys.

## Phase 1: Setup (shared infrastructure)

Prepare the existing workspace without new dependencies.

- [ ] T001 [P] Initialize isolated PostgreSQL, sandbox mail, provider callbacks, webhook recorder and second-origin embed using specs/001-session-packs/quickstart.md and .env.example. Keep secrets local.
- [ ] T002 [P] Build reusable six-host, hidden-event, connected seller, verified identities and clock fixtures in packages/features/session-packs/testing/fixtures.ts using existing factories.

## Phase 2: Foundational (blocking prerequisites)

Complete all storage, authorization and recovery primitives before any story.

- [ ] T003 Define Offer relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Offer.id, Offer.sellerId, Offer.title, Offer.slug, Offer.description, Offer.sessions, Offer.price, Offer.currency, Offer.paymentApp, Offer.accountId, Offer.validityDays, Offer.buyerLimit, Offer.createdAt, Offer.archivedAt.
- [ ] T004 Define Coverage relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Coverage.offerId, Coverage.eventTypeId.
- [ ] T005 Define Purchase relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Purchase.id, Purchase.reference, Purchase.managementLocator, Purchase.offerId, Purchase.buyerName, Purchase.buyerEmail, Purchase.origin, Purchase.titleSnapshot, Purchase.sessionsSnapshot, Purchase.priceSnapshot, Purchase.currencySnapshot, Purchase.validitySnapshot, Purchase.total, Purchase.used, Purchase.reserved, Purchase.status, Purchase.createdAt, Purchase.activatedAt, Purchase.expiresAt, Purchase.closedAt.
- [ ] T006 Define Checkout relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Checkout.purchaseId, Checkout.sellerAccount, Checkout.provider, Checkout.requestKey, Checkout.providerCheckoutId, Checkout.transactionId, Checkout.expectedAmount, Checkout.currency, Checkout.state, Checkout.deadline, Checkout.nextCheckAt.
- [ ] T007 Define Member relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Member.purchaseId, Member.name, Member.email.
- [ ] T008 Define Challenge relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Challenge.tokenDigest, Challenge.email, Challenge.clientBindingDigest, Challenge.audience, Challenge.deadline, Challenge.verifiedAt, Challenge.consumedAt.
- [ ] T009 Define Reservation relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Reservation.purchaseId, Reservation.requestKey, Reservation.payloadDigest, Reservation.occurrenceKey, Reservation.seatOrdinal, Reservation.state, Reservation.leaseDeadline, Reservation.fencingVersion.
- [ ] T010 Define Redemption relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Redemption.id, Redemption.purchaseId, Redemption.reservationId, Redemption.bookingUid, Redemption.seatReference, Redemption.bookingId, Redemption.bookingSeatId, Redemption.spentAt, Redemption.predecessorId, Redemption.transferredAt, Redemption.returnedAt.
- [ ] T011 Define Audit relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Audit.id, Audit.time, Audit.actorKind, Audit.actorId, Audit.purchaseId, Audit.operationKey, Audit.action, Audit.bookingUid, Audit.seatReference, Audit.previousUsed, Audit.nextUsed, Audit.previousTotal, Audit.nextTotal, Audit.delta, Audit.note.
- [ ] T012 Define Outbox relations, indexes and constraints in packages/prisma/schema.prisma per data-model.md Outbox.actionKey, Outbox.type, Outbox.recordReference, Outbox.dueAt, Outbox.lease, Outbox.attempts, Outbox.deliveredAt, Outbox.lastErrorCategory.
- [ ] T013 Generate and inspect additive packages/prisma/migrations/20261224000100_session_packs/migration.sql including counter checks, uniqueness, history retention and default-off Feature seed. Deploy locally and regenerate Prisma client.
- [ ] T014 [P] Register global session-packs in packages/features/flags/config.ts with Admin Features control and persist explicit override provenance in packages/features/session-packs/FeatureGate.ts on admin writes. Gate reads globally and share-lock fresh state for new operations.
- [ ] T015 [P] Implement normalized identity, opaque identifiers, UTC conversion, strict Zod input and safe no-store error projections in packages/features/session-packs/contracts.ts. Use ErrorWithCode and translate only at routers.
- [ ] T016 Implement minimal select projections and ordered transactional locks in packages/features/session-packs/PackRepository.ts. Coordinate flag, offer, purchase, reservation and use locks, bounded retries and authorized payload-bound replay in packages/features/session-packs/TransactionService.ts.
- [ ] T017 Implement atomic audit and outbox writes with stable unit keys in packages/features/session-packs/LedgerService.ts and authenticated leased dispatch with retry, stuck-work alerts and sanitized errors in apps/web/app/api/cron/session-packs/route.ts. Keep external calls outside transactions.

## Phase 3: User Story 1 - Sell a practice-wide pass (P1) 🎯 MVP

**Goal** Enable cross-host sales. **Independent test** Publish six public classes, replay settlement and archive. Expect one ten-credit activation, one receipt and no further sales.


### Tests

- [ ] T018 [P] [US1] Cover flag, ownership, invalid terms, search, live coverage, copying, deletion, snapshots and online/offline cap races in packages/features/session-packs/session-packs.sales.integration.test.ts.
- [ ] T019 [P] [US1] Exercise start, query, cancellation, forged, mismatched, delayed and repeated callbacks across all six adapters in packages/app-store/_utils/payments/session-packs.contract.test.ts.
- [ ] T020 [P] [US1] Exercise connected seller without events, profile grouping, hidden events, pending redirect and archive in apps/web/playwright/session-packs.sales.e2e.ts.

### Implementation

- [ ] T021 [US1] Implement owner CRUD, unique copies, purchase-aware deletion, archive, public event search by host, username or title, live visibility by ID and cache invalidation in packages/features/session-packs/OfferService.ts. Validate terms and installed account/currency and suspend uncovered sales.
- [ ] T022 [US1] Implement cap locking across normalized pending and lifetime sales, immutable snapshots, offline issuance and once-only UTC activation with audit and confirmation intent in packages/features/session-packs/PurchaseService.ts.
- [ ] T023 [US1] Define pack checkout start, status and cancel by stable key using PaymentServiceMap and seller destination in packages/app-store/_utils/payments/PackCheckout.ts. Keep minor-unit conversion at adapters.
- [ ] T024 [P] [US1] Implement and register Stripe and PayPal adapters with authenticated callbacks in packages/app-store/stripepayment/lib/packCheckout.ts and packages/app-store/paypal/lib/packCheckout.ts.
- [ ] T025 [P] [US1] Implement and register HitPay and Alby equivalents in packages/app-store/hitpay/lib/packCheckout.ts and packages/app-store/alby/lib/packCheckout.ts.
- [ ] T026 [P] [US1] Implement and register BTCPay and mock equivalents in packages/app-store/btcpayserver/lib/packCheckout.ts and packages/app-store/mock-payment-app/lib/packCheckout.ts.
- [ ] T027 [US1] Dispatch pack callbacks before booking logic in packages/app-store/_utils/payments/handlePaymentSuccess.ts and provider entry points. Match settled purchase, transaction, account, amount and currency in packages/features/session-packs/SettlementService.ts. Quarantine conflicts and reconcile uncertain attempts via cron even after archive or disablement. Release capacity only on definitive failure or cancellation.
- [ ] T028 [US1] Deliver Pack purchased with terms and private Manage link through packages/emails/templates/PackPurchased.tsx and packages/features/session-packs/LedgerService.ts.
- [ ] T029 [US1] Mount authenticated packs searchEvents, create, update, duplicate, archive, delete and issue in packages/trpc/server/routers/viewer/_router.tsx and public offer, checkout and opaque status in packages/trpc/server/routers/publicViewer/_router.tsx. Apply strict contracts and cursor pagination.
- [ ] T030 [P] [US1] Add payment-connected Packs navigation in apps/web/modules/shell/Shell.tsx and guarded editor with searchable coverage and lifecycle actions in apps/web/app/(use-page-wrapper)/packs/page.tsx.
- [ ] T031 [P] [US1] Add profile Packs tab in apps/web/app/(booking-page-wrapper)/[user]/page.tsx and grouped host avatars, terms, buyer form and status-driven checkout in apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx.
- [ ] T032 [US1] Localize seller, sale, admin and receipt copy in packages/i18n/locales/en/common.json.

## Phase 4: User Story 2 - Spend a session on web or embed (P1)

**Goal** Redeem without extra payment. **Independent test** Seed two purchases, book on both surfaces, switch and opt out. Verify seven becomes six after one use and only one competing last-credit request succeeds.


### Tests

- [ ] T033 [P] [US2] Test proof binding, enumeration resistance, guarded history, eligibility ordering and recipient/webhook projections in packages/features/session-packs/session-packs.access.test.ts.
- [ ] T034 [P] [US2] Test exact expiry, stale coverage, payment bypass, pending approval, replay, crash rollback and 100 synchronized last-credit races in packages/features/session-packs/session-packs.spend.integration.test.ts.
- [ ] T035 [P] [US2] Exercise stale email changes, default, switching, opt-out, ordinary checkout and receipts in apps/web/playwright/session-packs.booking.e2e.ts and apps/web/playwright/session-packs.embed.e2e.ts using the embed runner.

### Implementation

- [ ] T036 [US2] Implement verified account or generic rate-limited email challenge, Cal-origin one-use verification and initiating-secret exchange in packages/features/session-packs/IdentityService.ts and apps/web/app/(booking-page-wrapper)/packs/verify/page.tsx. Enforce contract lifetimes, audience and email binding.
- [ ] T037 [US2] Implement current buyer/member checks, covered-first discovery across sellers, exhaustion, expiry tie breaks, upcoming details and guarded paginated history in packages/features/session-packs/AccessService.ts.
- [ ] T038 [US2] Expose discovery, startVerification, verify, exchange and locator-only manage via packages/trpc/server/routers/publicViewer/_router.tsx. Apply booking lookup limits before queries and exclude secrets from logs and caches.
- [ ] T039 [US2] Build verified balance, members, history and eligible event preselection links in apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx with appointment-level permissions.
- [ ] T040 [US2] Accept optional reference, request ID and transient proof in packages/features/bookings/lib/bookingCreateBodySchema.ts. Resolve primary identity in packages/features/bookings/lib/service/RegularBookingService.ts and strip proof before storage or forwarding.
- [ ] T041 [US2] Implement locked commit-time contract checks and idempotent direct debit with use, audit and enrichment intent in packages/features/session-packs/SpendService.ts. Reject stale selections with FR-014 copy and no fallback.
- [ ] T042 [US2] Join individual creation and debit in packages/features/bookings/lib/handleNewBooking/createBooking.ts. Preserve ordinary checks and pending approval, mark paid and bypass handlePayment only for committed use in packages/features/bookings/lib/service/RegularBookingService.ts. Retry enrichment independently.
- [ ] T043 [P] [US2] Implement 400 ms valid-email debounce, stale generation rejection, memory-only embed proof and reset on edit in apps/web/modules/bookings/components/Booker.tsx. Render Your sessions, preselection, switch, persistent opt-out and FR-013 controls in apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx.
- [ ] T044 [P] [US2] Show verified title and resulting balance in apps/web/app/(booking-page-wrapper)/booking-successful/[uid]/page.tsx and instructor Paid with pack in apps/web/components/booking/BookingListItem.tsx.
- [ ] T045 [P] [US2] Replace payment sections by recipient in packages/features/bookings/lib/BookingEmailSmsHandler.ts, limiting Manage links to authorized clients and isolating guests. Add only affected packPurchaseReference to BOOKING_CREATED in packages/features/bookings/lib/getWebhookPayloadForBooking.ts. Leave calendar text unchanged.
- [ ] T046 [US2] Localize verification, management, booking, refusal and email copy in packages/i18n/locales/en/common.json.

## Phase 5: User Story 3 - Move or cancel an appointment (P1)

**Goal** Preserve paid rights. **Independent test** Move twice with five of six left, replay obsolete cancellation, then cancel the latest twice and expect six.


### Tests

- [ ] T047 [P] [US3] Cover rollback, successor chains, concurrent returns, expiry, closure and disablement in packages/features/session-packs/session-packs.moves.integration.test.ts.
- [ ] T048 [P] [US3] Exercise both actors, request reschedule, rejection, series and deleted-seat routes with seeded uses in packages/features/session-packs/session-packs.cancel.integration.test.ts.

### Implementation

- [ ] T049 [US3] Implement locked live-only transfer and conditional once-only return with audit in packages/features/session-packs/LifecycleService.ts. Preserve moves and returns after expiry, closure or disablement.
- [ ] T050 [US3] Join original retirement, paid successor and unchanged balance in packages/features/bookings/lib/handleNewBooking/createBooking.ts and bypass new spend on authorized moves in packages/features/bookings/lib/service/RegularBookingService.ts. Roll back both sides on failure.
- [ ] T051 [P] [US3] Integrate pre-start host, attendee and series returns in packages/features/bookings/lib/handleCancelBooking.ts and affected seat returns before deletion in packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts.
- [ ] T052 [P] [US3] Return rejected approvals in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and host requests in packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts within cancellation writes. Require fresh selection after requests.

## Phase 6: User Story 4 - Share and schedule a term (P2)

**Goal** Share one balance safely. **Independent test** Add two members, spend ten of twelve on a series and two on seats. Refuse a third seat and deny removed members even with open forms.


### Tests

- [ ] T053 [P] [US4] Test buyer-only member changes, cap races, duplicates, forwarded links, guests and immediate revocation in packages/features/session-packs/session-packs.members.integration.test.ts.
- [ ] T054 [P] [US4] Test full-cost refusal, mixed seats, partial failure, stale workers and repeated recovery in packages/features/session-packs/session-packs.series.integration.test.ts.

### Implementation

- [ ] T055 [US4] Implement locked buyer-only add/remove without mail in packages/features/session-packs/MemberService.ts and expose addMember/removeMember in packages/trpc/server/routers/publicViewer/_router.tsx. Recheck membership on every read and spend.
- [ ] T056 [US4] Add buyer controls and shared read-only history to apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx. Guard each booking action independently.
- [ ] T057 [US4] Implement durable full-cost holds, fenced per-unit commits, saved outcomes and unused-only lease recovery in packages/features/session-packs/ReservationService.ts. Register recovery in apps/web/app/api/cron/session-packs/route.ts.
- [ ] T058 [US4] Reserve validated occurrences times seats before processing in packages/features/bookings/lib/service/RecurringBookingService.ts and pass unit keys through packages/features/bookings/lib/service/RegularBookingService.ts. Resume from committed outcomes.
- [ ] T059 [US4] Atomically debit first and additional booked seats in packages/features/bookings/lib/handleNewBooking/createBooking.ts and packages/features/bookings/lib/handleSeats/handleSeats.ts. Exclude non-seat guests and scope payment, receipts, transfers and returns to each seat.
- [ ] T060 [US4] Limit web and embed recurrence by available credits divided by requested seats in apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx and translate family controls in packages/i18n/locales/en/common.json.

## Phase 7: User Story 5 - Reconcile sales and balances (P2)

**Goal** Explain and control balances. **Independent test** Issue cash, adjust with a note and close. Verify seller-only history, refusal of further spending and no automatic refund.


### Tests

- [ ] T061 [P] [US5] Test issue replay, seller isolation, pagination, adjustments against holds, closure and audit in packages/features/session-packs/session-packs.holders.integration.test.ts.
- [ ] T062 [P] [US5] Test reminder transitions, release, retry, suppression and five fixture metrics in packages/features/session-packs/session-packs.reporting.test.ts.

### Implementation

- [ ] T063 [US5] Implement seller-scoped holder summaries, linked redemptions, audit history, idempotent noted adjustments and terminal closure in packages/features/session-packs/HolderService.ts. Protect commitments and retain appointments.
- [ ] T064 [US5] Expose holders, holder, adjust and close in packages/trpc/server/routers/viewer/_router.tsx and wire issue to Add holder with status, history and controls in apps/web/app/(use-page-wrapper)/packs/holders/page.tsx.
- [ ] T065 [US5] Implement low transition and seven-day expiry intents, delivery rechecks and deduplication in packages/features/session-packs/ReminderService.ts. Connect activation, ledger changes, hold release and cron to packages/emails/templates/PackReminder.tsx.
- [ ] T066 [US5] Capture durable creation and coverage-at-booking facts including ordinary units in packages/features/session-packs/OfferService.ts and packages/features/bookings/lib/service/RegularBookingService.ts. Compute all FR-023 metrics in packages/features/session-packs/MetricsService.ts using stable IDs, excluding transfers and personal data and freezing unused credits at expiry before later edits.
- [ ] T067 [US5] Translate Holders and reminder copy in packages/i18n/locales/en/common.json.

## Phase 8: Polish & cross-cutting concerns

Release only after all five checkpoints.

- [ ] T068 [P] Run focused Vitest, PostgreSQL, web and embed commands from specs/001-session-packs/quickstart.md with nonzero collection. Verify provider parity, six-host ten-use trial, role isolation, crash recovery and SC-004 race counts. Record anonymized results there.
- [ ] T069 [P] Run Biome on touched paths and yarn type-check:ci --force from package.json. Review indexed lookup plans against packages/prisma/schema.prisma and ensure no external I/O under locks.
- [ ] T070 Record SC-001 and SC-002 timed trials and action counts in specs/001-session-packs/quickstart.md. Document partner opt-in 2027-02-22 and v6.5 default-on 2027-04-12 for untouched instances only. Implement override-safe rollout in packages/features/session-packs/FeatureGate.ts and verify rollback preserves history, settlement, audit, moves and returns.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Release checks.

US2 uses US1 activation. US3 uses US2 debits. US4 extends both booking and lifecycle paths. US5 can start seller controls after US1 with seeded ledger entries, but reporting and reminder validation need US2–4. Within phases follow ID order except for parallel groups below. Serialize edits to shared routers, translations and booking services.

### Parallel examples by story

- US1 runs T018–T020 together, then T024–T026 after T023 and T030–T031 after T029.
- US2 runs T033–T035 together and T043–T045 after T042.
- US3 runs T047–T048 together and T051–T052 after T050.
- US4 runs T053 and T054 together against separate fixture purchases.
- US5 runs T061 and T062 together with isolated clocks and data.

## Implementation strategy

Deliver through T032 as a sandbox sales MVP. Use seeded records to verify each subsequent increment independently. Keep public rollout gated until spending, returns, sharing, oversight and release checks pass. Split storage, service, transport and UI work into reviews under 500 changed code lines and 10 code files each. Follow plan.md approval boundaries for future implementation. Use direct imports, page-level permissions and server-side authorization throughout.

