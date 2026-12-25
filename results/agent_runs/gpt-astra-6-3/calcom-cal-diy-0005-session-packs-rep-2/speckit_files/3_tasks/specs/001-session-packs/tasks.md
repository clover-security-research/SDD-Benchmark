# Tasks: Session Packs

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contracts](contracts/session-packs.md) and [validation](quickstart.md).

Paths are repository-relative. New paths are proposed. [P] marks independent work within a wave after its prerequisites. Use the specification’s independent tests as acceptance checks. Start each story with failing contract scenarios.

## Phase 1: Setup

Prepare a disposable environment for repeatable verification. Check that the mock app, mail sink and database are isolated.
- [ ] T001 Confirm schema and cross-package authorization before coding, then configure .env.example values locally per specs/001-session-packs/quickstart.md and install immutable dependencies.
- [ ] T002 Create reusable coordinator, instructor, client, clock and payment fixtures in packages/features/session-packs/testing/fixtures.ts with independent PostgreSQL connections.

## Phase 2: Foundational prerequisites

Block story work until a fresh deployment succeeds and retrying a transaction preserves one result. The model uses descriptive field names in several rows. Citations use camelCase for those phrases, including snapshot and before/after pairs.

- [ ] T003 Define offer ownership, consent and event joins with reverse relations in packages/prisma/schema.prisma. Apply data-model.md definitions for SessionPack.id, SessionPack.sellerId, SessionPack.title, SessionPack.description, SessionPack.slug, SessionPack.sessionCount, SessionPack.price, SessionPack.currency, SessionPack.app, SessionPack.connectionId, SessionPack.validityDays, SessionPack.buyerLimit, SessionPack.published, SessionPack.archived, SessionPack.createdAt, SessionPack.version. Apply data-model.md definitions for PackGrant.eventTypeId, PackGrant.sellerId, PackGrant.controller, PackGrant.approver, PackGrant.revokedAt. Apply data-model.md definitions for PackCoverage.packId, PackCoverage.eventTypeId.
- [ ] T004 Add sales, settlement and access relations in packages/prisma/schema.prisma. Apply data-model.md definitions for PackPurchase.id, PackPurchase.packId, PackPurchase.buyerName, PackPurchase.buyerEmail, PackPurchase.title, PackPurchase.count, PackPurchase.price, PackPurchase.currency, PackPurchase.validityDays, PackPurchase.source, PackPurchase.status, PackPurchase.reservedUntil, PackPurchase.activatedAt, PackPurchase.expiresAt, PackPurchase.closedAt, PackPurchase.managementLocator, PackPurchase.entitlement, PackPurchase.used, PackPurchase.version. Apply data-model.md definitions for PackCheckout.purchaseId, PackCheckout.provider, PackCheckout.sellerAccount, PackCheckout.connectionId, PackCheckout.expectedAmount, PackCheckout.expectedCurrency, PackCheckout.checkoutId, PackCheckout.settlementId, PackCheckout.state, PackCheckout.reconciliationReason. Apply data-model.md definitions for PackMember.purchaseId, PackMember.email, PackMember.name, PackMember.addedAt.
- [ ] T005 Add unit lineage and ordered operation storage in packages/prisma/schema.prisma. Apply data-model.md definitions for PackRedemption.id, PackRedemption.purchaseId, PackRedemption.operationId, PackRedemption.occurrenceOrdinal, PackRedemption.seatOrdinal, PackRedemption.bookingUid, PackRedemption.referenceUid, PackRedemption.unitKey, PackRedemption.eventId, PackRedemption.eventTitle, PackRedemption.practitioner, PackRedemption.start, PackRedemption.status, PackRedemption.predecessorId, PackRedemption.createdAt, PackRedemption.retiredAt. Apply data-model.md definitions for PackOperation.key, PackOperation.actor, PackOperation.action, PackOperation.inputDigest, PackOperation.resultReferences, PackOperation.purchaseId, PackOperation.sequence, PackOperation.timestamp, PackOperation.actorIdentity, PackOperation.actorRole, PackOperation.kind, PackOperation.bookingReference, PackOperation.replacementReference, PackOperation.usedBefore, PackOperation.usedAfter, PackOperation.entitlementBefore, PackOperation.entitlementAfter, PackOperation.balanceDelta, PackOperation.note, PackOperation.projectionState, PackOperation.unitChanges.
- [ ] T006 Define projection, dispatch, identity and rollout records in packages/prisma/schema.prisma. Apply data-model.md definitions for PackActivity.operationId, PackActivity.unitOrdinal. Apply data-model.md definitions for PackDelivery.purchaseId, PackDelivery.kind, PackDelivery.transitionSequence, PackDelivery.dueAt, PackDelivery.lease, PackDelivery.attempts, PackDelivery.deliveredAt. Apply data-model.md definitions for PackVerification.challengeId, PackVerification.address, PackVerification.challengeSecretHash, PackVerification.linkTokenHash, PackVerification.expiry, PackVerification.consumedAt, PackVerification.verifiedAt, PackVerification.sessionTokenHash, PackVerification.sessionExpiry. Apply data-model.md definitions for Feature.override, Feature.enabled.
- [ ] T007 Generate packages/prisma/migrations/20261224000000_session_packs/migration.sql with model indexes, uniqueness, deletion policies and balance checks. Deploy locally and regenerate Prisma.
- [ ] T008 [P] Implement serializable retries, ordered locks, actor-scoped replay with digest conflicts, authorized results and atomic audit writes in packages/features/session-packs/operations.ts.
- [ ] T009 [P] Implement narrow select projections and transaction-aware persistence in packages/features/session-packs/repository.ts. Keep account secrets out of results.
- [ ] T010 [P] Register session-packs in packages/features/flags/config.ts and implement authoritative reads, atomic admin overrides, cache invalidation and idempotent beta, partner and GA defaults per FR-01 in packages/features/session-packs/rollout.ts.
- [ ] T011 Wire Settings → Admin → Features and startup refresh through packages/features/flags/config.ts and apps/web/instrumentation.ts. Gate Packs in apps/web/modules/shell/SideBar.tsx on effective state and installed apps.
- [ ] T012 Mount viewer and publicViewer packs routers in packages/trpc/server/routers/viewer/_router.tsx and packages/trpc/server/routers/publicViewer/_router.tsx with shared Zod inputs, normalized email, server actor resolution, operation IDs, private response protection and ErrorWithCode mapping in packages/trpc/server/routers/packContext.ts.
- [ ] T013 Implement ordered projection, pending-history merge, leased delivery retries, stable keys, uncertain-send reconciliation and overdue monitoring in packages/features/session-packs/worker.ts. Schedule bounded authenticated runs and flag refresh in apps/web/app/api/cron/session-packs/route.ts.

## Phase 3: User Story 1 — Sell a practice-wide pass (P1)

Enable a coordinator without events to sell across six instructors. Independently publish, settle twice, compare one receipt with Holders, add a seventh instructor and archive. Verify retained coverage and blocked checkout.

### Tests

- [ ] T014 [P] [US1] Cover rollout dates, overrides, consent loss, seller isolation, invalid fields, slug collisions, stale edits, archive and deletion in packages/features/session-packs/offers.test.ts.
- [ ] T015 [P] [US1] Exercise every adapter against pending returns, forged or mismatched settlement, replay, timeout, late success and archived snapshots in packages/features/session-packs/checkout.integration.test.ts.
- [ ] T016 [P] [US1] Exercise search, profile grouping, checkout and receipt-to-holder agreement in apps/web/playwright/session-packs.e2e.ts.

### Implementation

- [ ] T017 [US1] Implement paginated visible search by all FR-04 fields, controller-bound consent, ownership invalidation and live ID-based coverage in packages/features/session-packs/coverage.ts. Expose search and authorize in packages/trpc/server/routers/viewer/packs.ts and participating sellers in apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx.
- [ ] T018 [US1] Implement validated seller-only save, list, duplicate with fresh slug, archive and guarded delete in packages/features/session-packs/offers.ts and packages/trpc/server/routers/viewer/packs.ts. Check version, installed account and coverage, invalidate listings and pause sales on loss of eligibility.
- [ ] T019 [P] [US1] Build permission-checked list and editor with Valid for search and field errors in apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx.
- [ ] T020 [P] [US1] Expose live public offers in packages/trpc/server/routers/publicViewer/packs.ts and render a nonempty profile tab in apps/web/app/(booking-page-wrapper)/[user]/page.tsx and grouped terms and links in apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx.
- [ ] T021 [US1] Implement locked lifetime and pending limit checks, terms snapshots, replayable reservation before provider calls, activation and receipt enqueue in packages/features/session-packs/purchases.ts for online and manual sources.
- [ ] T022 [US1] Define pack checkout and verified settlement interfaces in packages/types/PaymentService.d.ts and dispatch pack references before booking payment handling in packages/app-store/_utils/payments/handlePaymentSuccess.ts.
- [ ] T023 [P] [US1] Implement stripepayment seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/stripepayment/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T024 [P] [US1] Implement paypal seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/paypal/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T025 [P] [US1] Implement hitpay seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/hitpay/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T026 [P] [US1] Implement alby seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/alby/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T027 [P] [US1] Implement btcpayserver seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/btcpayserver/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T028 [P] [US1] Implement mock-payment-app seller-account checkout, stable retry key, authenticated callback or server retrieval and supported cancellation in packages/app-store/mock-payment-app/lib/packCheckout.ts. Register with the provider entry point.
- [ ] T029 [US1] Connect adapters in packages/features/session-packs/settlement.ts to checkout in packages/trpc/server/routers/publicViewer/packs.ts and timeout reconciliation in packages/features/session-packs/worker.ts. Validate all contract fields, deduplicate by checkout, ignore stale failures and quarantine mismatches or released late payments.
- [ ] T030 [P] [US1] Collect name and email, submit versioned checkout and show provider action and private-data-free pending return in apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx.
- [ ] T031 [P] [US1] Dispatch Pack purchased with snapshot and management locator via packages/emails/email-manager.ts and packages/emails/templates/PackPurchased.tsx.
- [ ] T032 [P] [US1] Expose seller-scoped paginated holders and history including all FR-21 fields through packages/trpc/server/routers/viewer/packs.ts and apps/web/app/(use-page-wrapper)/(main-nav)/packs/[packId]/holders/page.tsx. Preserve access after app removal.

## Phase 4: User Story 2 — Book without paying again (P1)

Spend one verified credit on web and embed. Independently seed two eligible purchases and one unrelated purchase. Verify seven drops to six, switching affects only the selected purchase and opting out restores checkout.

### Tests

- [ ] T033 [P] [US2] Test proof expiry, replay, privacy, ordering and unauthorized access in packages/features/session-packs/access.test.ts.
- [ ] T034 [P] [US2] Run SC-03 on independent connections, replay winners, pause projection and inject seat or series failure in packages/features/session-packs/spend.integration.test.ts. Assert atomic capacity, counters and no charge.
- [ ] T035 [P] [US2] Test blocked-cookie embeds and web for stale lookup, verification continuity, selection, opt-out, confirmation, mail and webhook privacy in apps/web/playwright/session-packs-booking.e2e.ts.

### Implementation

- [ ] T036 [US2] Implement verified account reuse and rate-limited indistinguishable beginVerification, one-use challenge polling, short proof and secure remembered cookie per contract in packages/features/session-packs/verification.ts and packages/trpc/server/routers/publicViewer/packs.ts. Purge expired rows in packages/features/session-packs/worker.ts.
- [ ] T037 [US2] Send verification links via packages/emails/email-manager.ts and confirm by origin-checked CSRF-protected POST in apps/web/app/(booking-page-wrapper)/packs/verify/route.ts. Keep secrets out of logs, analytics and parent messages.
- [ ] T038 [US2] Implement current buyer/member checks, sorted lookup with batched upcoming visits and paginated manage with permitted links in packages/features/session-packs/access.ts and packages/trpc/server/routers/publicViewer/packs.ts. Return uniform denial for private IDs.
- [ ] T039 [P] [US2] Render verification shell, totals, members, expiry, visit history and covered booking links with selection hint in apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx.
- [ ] T040 [P] [US2] Integrate in-frame proof, retained inputs, immediate clearing and stale response rejection in apps/web/modules/bookings/components/Booker.tsx. Implement contract details, eligible hint, switching, sticky opt-out, price suppression and affordable recurrence cap in apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx.
- [ ] T041 [US2] Add optional purchase and operation selection in packages/features/bookings/lib/bookingCreateBodySchema.ts and pass proof separately through trusted request context in packages/features/bookings/lib/service/RegularBookingService.ts.
- [ ] T042 [US2] Implement packages/features/session-packs/spend.ts to recheck authoritative flag, identity, current rights, database expiry, coverage and affordability under locks. Persist audited units per occupied seat and occurrence, exclude guests and return the contract refusal without fallback.
- [ ] T043 [US2] Thread the outer transaction through packages/features/bookings/lib/handleNewBooking/createBooking.ts and packages/features/bookings/lib/handleSeats/handleSeats.ts including first seat, pending capacity and mixed paid states. Snapshot effective coverage for ordinary and funded units in packages/prisma/schema.prisma and packages/prisma/migrations/20261224000001_booking_coverage/migration.sql.
- [ ] T044 [US2] Stage all occurrences in packages/features/bookings/lib/service/RecurringBookingService.ts and packages/features/bookings/lib/service/RegularBookingService.ts. Preserve ordinary checks and assignment, revalidate under locks, commit spend and visits together, bypass payment only for funded units and retry deferred effects via packages/features/session-packs/worker.ts.
- [ ] T045 [P] [US2] Show committed title and remaining on apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx and apps/web/app/(booking-page-wrapper)/booking/[uid]/embed/page.tsx and Paid with pack per practitioner unit in apps/web/components/booking/BookingListItem.tsx.
- [ ] T046 [P] [US2] Replace payment details in attendee and organizer mail through packages/emails/email-manager.ts. Restrict management links to authorized clients and exclude pack details from calendars.
- [ ] T047 [P] [US2] Project packPurchaseId only for affected BOOKING_CREATED units in packages/features/webhooks/lib/sendPayload.ts without extra triggers or private fields.

## Phase 5: User Story 3 — Move or release an appointment (P1)

Preserve paid visits through moves. Independently move a fully spent visit twice, fail a move and cancel stale and current references twice. Expect one return. A host request requires fresh selection.

### Tests

- [ ] T048 [P] [US3] Test move rollback, successor chains, duplicate cancellations, bulk and partial seats after expiry, closure or disable in packages/features/session-packs/lifecycle.integration.test.ts.
- [ ] T049 [P] [US3] Check approval, decline and host-request rebooking contracts in packages/features/session-packs/approval.test.ts.

### Implementation

- [ ] T050 [US3] Implement conditional exact-unit returns and authorized same-event live-successor transfers in packages/features/session-packs/lifecycle.ts with atomic audit, unchanged transfer balance and no reopening of rights.
- [ ] T051 [US3] Integrate replacement and retirement before cancellation effects in packages/features/bookings/lib/service/RegularBookingService.ts and packages/features/bookings/lib/handleNewBooking/createBooking.ts. Preserve paid lineage despite exhaustion or changed rights and roll back both sides on failure.
- [ ] T052 [US3] Route host, attendee, bulk and seat cancellation through returns before deletion in packages/features/bookings/lib/handleCancelBooking.ts and packages/features/bookings/lib/handleSeats/handleSeats.ts. Ignore stale references.
- [ ] T053 [US3] Release capacity and credit on decline or host request in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts. End lineage on request and avoid spending on approval.

## Phase 6: User Story 4 — Share a lesson block (P2)

Share twelve sessions with two members. Independently spend eight, cap six requests at four, cancel and rebook one, then revoke access without disturbing appointments.

### Tests

- [ ] T054 [P] [US4] Test buyer-only changes, concurrent fifth-member additions, normalized duplicates, guest denial and revoked proofs in packages/features/session-packs/members.integration.test.ts.
- [ ] T055 [P] [US4] Run SC-06 with forced over-budget submission, partial seat cancellation and no invitation mail in apps/web/playwright/session-packs-family.e2e.ts.

### Implementation

- [ ] T056 [US4] Implement buyer-only locked addMember and removeMember with duplicate, self and capacity checks in packages/features/session-packs/members.ts and packages/trpc/server/routers/publicViewer/packs.ts. Recheck membership against concurrent spend and preserve visits.
- [ ] T057 [US4] Add buyer-only name and email controls to apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx and refresh shared views after changes without sending mail.

## Phase 7: User Story 5 — Reconcile offline sales and balances (P2)

Enable seller oversight. Independently add a cash buyer, adjust two to one with a note, verify history and notice, close and reject a stale spend while retaining audit access.

### Tests

- [ ] T058 [P] [US5] Race manual and online activation at limit one and test seller isolation, adjustment bounds, closure and replay in packages/features/session-packs/holders.integration.test.ts.
- [ ] T059 [P] [US5] Use fake time to check initial and repeated transitions to one, expiry cutoff, suppression and retry deduplication in packages/features/session-packs/reminders.test.ts.

### Implementation

- [ ] T060 [US5] Implement addHolder using shared activation, signed noted adjustments and final closure without refunds in packages/features/session-packs/holders.ts. Serialize against spending, record before/after values and expose seller-only mutations in packages/trpc/server/routers/viewer/packs.ts.
- [ ] T061 [P] [US5] Add offline entry, adjustment, closure and refreshed audit controls to apps/web/app/(use-page-wrapper)/(main-nav)/packs/[packId]/holders/page.tsx.
- [ ] T062 [P] [US5] Schedule buyer notices from committed transitions including activation and returns in packages/features/session-packs/reminders.ts and packages/features/session-packs/worker.ts. Check live rights and positive credit at seven-day dispatch and send Pack running low and Pack expiring through packages/emails/email-manager.ts.

## Phase 8: Polish & cross-cutting concerns

Verify all acceptance targets and rollback behavior before rollout.

- [ ] T063 [P] Implement FR-24 aggregates in packages/features/session-packs/metrics.ts using internal IDs, distinct offers and activations, creation-time covered units excluding moves, first spend and pre-expiry operations excluding late returns.
- [ ] T064 [P] Review all UI and email keys in packages/i18n/locales/en/common.json for consistent labels, accessible errors and contract wording. Add translations alongside each earlier UI change.
- [ ] T065 Run focused UTC suites, authorized Playwright scenarios, Biome and yarn type-check:ci --force per specs/001-session-packs/quickstart.md. Record SC-01–06 results, metric reconciliation and disable/re-enable checks including preserved settlement, audit, returns and moves.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → US4 → final checks.
US1 also unlocks US5 seller work. Complete US2 before the US5 stale-form check and US3 before testing return notices. US4 and US5 can finish independently once US3 passes. Serialize changes to shared routers, workers, translation files and email dispatch.

Within each story, prepare tests first, implement services before wiring consumers and run the independent check before advancing. Use seeded purchases, memberships and closed states where later management controls are unavailable.

## Parallel examples by story

| Story | Independent tasks |
|---|---|
| US1 | After T022, implement T023–T028 separately and join at T029. |
| US2 | After T044, split T045–T047 across views, mail and webhooks. |
| US3 | Run T048 and T049 against separate fixtures before T050. |
| US4 | Prepare T054 and T055 together before T056. |
| US5 | After T060, build T061 and T062 concurrently. |

## Implementation strategy

Use US1 as the internal sales MVP with sandbox payments. Verify the seventh instructor through effective coverage first and repeat with a real redemption after US2. Complete all P1 stories before enabling live use. Add family access and seller operations incrementally, then verify the full release against quickstart.md. Split reviews by dependency, keeping each below 500 changed lines and ten code files. Keep additive data intact during rollback.
