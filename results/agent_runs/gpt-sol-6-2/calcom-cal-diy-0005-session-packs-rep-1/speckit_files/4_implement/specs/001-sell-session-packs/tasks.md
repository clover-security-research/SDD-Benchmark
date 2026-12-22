---
description: "Implementation tasks for Session Packs"
---

# Tasks: Session Packs

**Input**: [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/session-packs.md), and [validation guide](quickstart.md).

**Format**: `T### [P?] [Story?] Description`. [P] marks work that can overlap once its named prerequisites are complete. Paths are repository-relative. New module names and the schema field names below are proposed where the design uses descriptive names.

**Validation**: Use each story's independent acceptance checks and the explicit beta scenarios in the specification. Split implementation into reviewable persistence, backend and UI slices under the repository's PR limits. Obtain the repository-required approvals during implementation before schema edits, cross-package changes or full E2E runs.

## Phase 1 — Setup

- [X] T001 Establish the Session Packs flag and disabled beta default in `packages/features/flags/config.ts`. Verify it is available to the existing Admin Features control and use the flag for new purchases and spends while allowing settlement and lifecycle recovery.

## Phase 2 — Foundational

- [X] T002 Add definitions and coverage in `packages/prisma/schema.prisma` and additive DDL in `packages/prisma/migrations/20261209000000_session_packs/migration.sql`. Apply [data-model.md](data-model.md) to `SessionPack.id`, `SessionPack.sellerId`, `SessionPack.credentialId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessionAllowance`, `SessionPack.priceMinor`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.purchaseLimit`, `SessionPack.status`, `SessionPack.createdAt`, `SessionPack.updatedAt`, `SessionPackCoverage.packId` and `SessionPackCoverage.eventTypeId`.
- [X] T003 Extend the schema and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_session_packs/migration.sql` with purchases, checkouts and membership. Apply [data-model.md](data-model.md) to `PackPurchase.id`, `PackPurchase.packId`, `PackPurchase.buyerName`, `PackPurchase.buyerEmail`, `PackPurchase.status`, `PackPurchase.sessionAllowance`, `PackPurchase.priceMinor`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.manageCode`, `PackPurchase.offlineSellerId`, `PackPurchase.adjustmentCount`, `PackPurchase.committedCount`, `PackCheckout.purchaseId`, `PackCheckout.provider`, `PackCheckout.accountRef`, `PackCheckout.idempotencyKey`, `PackCheckout.sessionRef`, `PackCheckout.paymentRef`, `PackCheckout.status`, `PackMember.purchaseId`, `PackMember.name` and `PackMember.email`. Index canonical email and purchase-limit queries.
- [X] T004 Extend the schema and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_session_packs/migration.sql` with ledger, delivery and challenge storage. Apply [data-model.md](data-model.md) to `PackRedemption.purchaseId`, `PackRedemption.requestKey`, `PackRedemption.unitKey`, `PackRedemption.acceptanceIdentity`, `PackRedemption.currentBookingId`, `PackRedemption.currentSeatId`, `PackRedemption.status`, `PackRedemption.createdAt`, `PackRedemption.updatedAt`, `PackAudit.operationKey`, `PackAudit.purchaseId`, `PackAudit.bookingId`, `PackAudit.seatId`, `PackAudit.actorType`, `PackAudit.actorId`, `PackAudit.usedBefore`, `PackAudit.usedAfter`, `PackAudit.createdAt`, `PackAudit.adjustmentDelta`, `PackAudit.note`, `PackAudit.predecessorBookingId`, `PackNotification.purchaseId`, `PackNotification.kind`, `PackNotification.scheduledAt`, `PackNotification.status`, `PackNotification.leaseUntil`, `PackNotification.providerMessageId`, `PackEmailChallenge.challengeHash`, `PackEmailChallenge.email` and `PackEmailChallenge.expiresAt`. Add history and due-work indexes, allow existing bookings without funding records, and regenerate Prisma types.
- [X] T005 [P] Implement canonical email, cryptographically random manage codes and balance calculations in `packages/features/session-packs/domain.ts`. Bind runtime normalization and code generation to [data-model.md](data-model.md) for `PackPurchase.buyerEmail`, `PackPurchase.manageCode`, `PackMember.email` and `PackEmailChallenge.email`.
- [X] T006 [P] Implement transaction-scoped definition and purchase locking, typed selects and audit/intent inserts in `packages/features/session-packs/repository.ts` after T004. Document definition-before-purchase acquisition and coordinate lock order with booking and seat writers.

## Phase 3 — User Story 1: Publish and sell a pack (P1)

**Goal**: Sell prepaid sessions through the seller's installed payment app.

**Independent test**: Publish a pack with a public event, buy as a guest and open the purchase email. Race same-email checkouts at limit one, replay verified settlement and archive with a payable checkout. Confirm one activation and email, preserved purchase terms, and immediate withdrawal from new sales.

- [X] T007 [P] [US1] Implement seller-owned create/edit/archive/duplicate/guarded-delete and published catalog projection in `packages/features/session-packs/offerService.ts`. Require an installed seller credential and eligible coverage, use the definition lock for writes and allocate a new slug on duplication.
- [X] T008 [P] [US1] Implement purchase admission and activation in `packages/features/session-packs/purchaseService.ts`. Serialize canonical-email quotas, snapshot terms, preserve ambiguous payable attempts, and atomically write activation, UTC expiry, audit and confirmation intent.
- [ ] T009 [P] [US1] Implement seller-scoped hosted purchase adapters and the lifecycle matrix in `packages/app-store/session-packs/adapters.ts` and `specs/001-sell-session-packs/contracts/payment-adapters.md`. Cover Stripe, PayPal, HitPay, Alby and BTCPay plus the test app where applicable. Verify amount conversion, finality, replay-safe creation/capture and definitive expiration in sandbox. Record any unsupported safe lifecycle as a launch gap.
- [X] T010 [US1] Wire signed callbacks, account-scoped settlement and replay/reconciliation of uncertain checkout creation and terminal state in `apps/web/app/api/session-packs/payments/[provider]/route.ts`, `packages/features/session-packs/checkoutService.ts` and `apps/web/app/api/tasks/cron/route.ts` after T008–T009. Keep redirect status scoped to an opaque checkout reference.
- [X] T011 [US1] Register owner, catalog and rate-limited checkout procedures in `packages/trpc/server/routers/session-packs/router.ts` and `packages/trpc/server/routers/viewer/_router.tsx` after T007 and T010. Apply typed input schemas, ownership checks and the contracted private cache and response rules.
- [X] T012 [P] [US1] Add seller Packs pages and eligible navigation in `apps/web/app/(use-page-wrapper)/settings/packs/page.tsx`, `apps/web/modules/users/components/PackOfferEditor.tsx` and `apps/web/modules/shell/navigation/Navigation.tsx` after T011. Include a basic public-event picker that US3 extends.
- [X] T013 [P] [US1] Add the Packs tab, grouped sales page, guest checkout and return status in `apps/web/server/lib/[user]/getServerSideProps.ts`, `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`, `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/return/page.tsx` after T011. Keep the profile accessible when a visible pack suppresses the single-event redirect.
- [X] T014 [P] [US1] Deliver the purchase confirmation via leased, deduplicated intent processing in `packages/features/session-packs/notificationWorker.ts`, `packages/emails/templates/pack-purchased.ts` and `packages/features/tasker/sessionPackNotifications.ts` after T008. Require idempotent delivery or queryable receipts and reconcile ambiguous sends before retrying. Use the same Manage pack URL contract that T017 and T039 implement.
- [X] T015 [US1] Connect the notification worker to the authenticated task cron in `apps/web/app/api/tasks/cron/route.ts` after T010 and T014.
- [X] T016 [US1] Localize owner, public sale, payment return and purchase email copy in `packages/i18n/locales/en/common.json`.

## Phase 4 — User Story 2: Spend a session while booking (P1)

**Goal**: Fund web and embedded bookings from verified pack eligibility.

**Independent test**: Seed a paid covered event and a purchase. Verify a buyer and member in web and cross-origin embed, book without a charge, clear selection to restore ordinary payment, and check concurrent, recurring, mixed-seat, retry and failure cases.

- [X] T017 [P] [US2] Implement proof issuance and verification in `packages/features/session-packs/emailProof.ts` and `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`. Reuse trusted account verification, atomically consume single-use challenges, bind embed exchange to the initiating frame, rate-limit hashed email and IP, and render a proof-gated buyer/current-member summary for the purchase email. Apply [data-model.md](data-model.md) to `PackEmailChallenge.challengeHash`, `PackEmailChallenge.email` and `PackEmailChallenge.expiresAt`.
- [X] T018 [P] [US2] Implement transactional spend and retry handling in `packages/features/session-packs/redemptionService.ts`. Recheck flag, proof, coverage, balance and current membership at durable acceptance; fence any necessary holds; persist unit identity, accepted association, usage snapshot and retryable accounting. Return the same result for same-input retries and reject changed intent under the same key.
- [X] T019 [US2] Add rate-limited, proof-gated eligible-email lookup and paginated upcoming summaries in `packages/features/session-packs/lookupService.ts` and `packages/trpc/server/routers/session-packs/router.ts` after T017 and T011. Implement contract ordering, normal booking-link authorization and private cache controls.
- [X] T020 [P] [US2] Extend booking input and regular/first-seat/additional-seat writes in `packages/features/bookings/lib/bookingCreateBodySchema.ts`, `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` after T017–T018. Preserve ordinary booking restrictions, skip payment for each funded unit, return typed ineligibility on stale selection and keep mixed-seat funding separate.
- [X] T021 [US2] Apply server recurring caps and collect committed occurrence results in `packages/features/bookings/lib/service/RecurringBookingService.ts` after T020. Each successful occurrence spends once and each failure spends zero.
- [X] T022 [P] [US2] Add the debounced Your sessions selection, hosted verification exchange and in-memory embed proof to `apps/web/modules/bookings/components/Booker.tsx` and `apps/web/modules/bookings/components/PackSessions.tsx` after T019 and the T020 input contract. Clear stale email results, honor valid preselection, default to earliest usable expiry, cap selection and allow explicit fallback to ordinary payment after pack rejection.
- [X] T023 [P] [US2] Show title and acceptance balance in `apps/web/app/(booking-page-wrapper)/booking-successful/[uid]/page.tsx` and `packages/emails/templates/pack-booking-payment.ts` after T020. Integrate the email block with ordinary attendee and organizer booking mail; expose Manage pack only for eligible attendees and keep calendar formatting ordinary.
- [X] T024 [P] [US2] Add optional opaque purchase reference to existing booking-created dispatch and both serializers in `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` after T020. Include the applicable seat reference in seated dispatch and keep ordinary payloads compatible.
- [X] T025 [US2] Localize Booker, verification, paid funding and typed eligibility error in `packages/i18n/locales/en/common.json` after T016.

## Phase 5 — User Story 3: Sell across a practice (P1)

**Goal**: Let coordinators cover multiple practitioners and have live coverage reflected in booking and host views.

**Independent test**: From a seller without event types, select six practitioners' visible types by name, username or title and book across them using one purchase. Add coverage after purchase and verify immediate usability, host visibility of paid status and owner-only holder access.

- [X] T026 [P] [US3] Implement paginated instance-wide event discovery in `packages/features/session-packs/publicEventPicker.ts` using the visibility baseline in `packages/features/eventtypes/lib/getEventTypesPublic.ts`. Resolve current public paths and host profiles, excluding deleted or hidden events.
- [X] T027 [US3] Extend the owner picker procedure and editor with search, pagination and multi-host coverage in `packages/trpc/server/routers/session-packs/router.ts` and `apps/web/modules/users/components/PackOfferEditor.tsx` after T012, T019 and T026. Preserve definition locking with admission and verify the grouped sales projection from T013.
- [X] T028 [P] [US3] Display seat-aware paid-with-pack funding in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and `apps/web/modules/bookings/components/PackFundingLabel.tsx` after T020. Wire the label into the ordinary Bookings list with existing organizer authorization and no holder data.

## Phase 6 — User Story 4: Move or cancel a booking (P1)

**Goal**: Transfer or return a prepaid unit exactly once under ordinary booking lifecycle rules.

**Independent test**: Reschedule a seeded funded booking twice after expiry, cancel the superseded booking and then retry final cancellation. Verify one return, no renewed eligibility, intact history and ordinary permissions. Exercise organizer request-reschedule, pending rejection, series/system cancellations and attendee-seat removal.

- [X] T029 [US4] Implement current-association compare-and-transfer, idempotent returns and authoritative audit snapshots in `packages/features/session-packs/bookingLifecycle.ts` after T018. Preserve entitlement for authorized same-event moves and return only while the cancelling booking or seat owns the unit.
- [X] T030 [P] [US4] Integrate regular, series and system cancellation and attendee-seat removal in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` after T029. Apply the return at the durable write and preserve timing and access rules.
- [X] T031 [P] [US4] Integrate host request-reschedule and organizer rejection in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` after T029. Reuse the return transition and ensure delegated cancellations cannot double-credit.
- [X] T032 [P] [US4] Move the association at replacement acceptance in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` after T020 and T029. Attach predecessor history and keep the superseded cancellation credit-free.

## Phase 7 — User Story 5: Manage a shared purchase (P2)

**Goal**: Give verified households shared access and sellers tools to manage offline purchases and balance exceptions.

**Independent test**: Add an offline holder, verify purchase email, add five members, reject a sixth, book as a member and then remove that member. Compare owner and client history, adjust with a required note, close after an external refund and check first low-balance and seven-day expiry reminders.

- [X] T033 [P] [US5] Implement buyer-only membership writes and authorized buyer/member history projections in `packages/features/session-packs/manageService.ts` after T017. Enforce canonical email uniqueness and current member cap under the purchase lock as specified by [data-model.md](data-model.md) for `PackMember.purchaseId` and `PackMember.email`. Share session summaries with ordinary booking-link authorization and send no invitation.
- [X] T034 [P] [US5] Implement owner-only holder projections, offline activation through T008, closure and noted whole-session adjustment in `packages/features/session-packs/holderService.ts`. Enforce archive and quota checks, preserve held/spent units and record actor, usage snapshots, note and delta.
- [X] T035 [P] [US5] Add transactional first low-balance intent and scheduled expiry eligibility in `packages/features/session-packs/redemptionService.ts` and `packages/features/session-packs/reminderService.ts` after T018 and T014. Recheck expiry eligibility at delivery and keep reminder keys stable across retries.
- [X] T036 [P] [US5] Add reminder templates in `packages/emails/templates/pack-running-low.ts` and `packages/emails/templates/pack-expiring.ts`; register those kinds in `packages/features/session-packs/notificationWorker.ts` after T014 and T035.
- [X] T037 [US5] Register proof-gated management and owner-only holder procedures in `packages/trpc/server/routers/session-packs/router.ts` after T027, T033 and T034. Return scoped, paginated data and preserve existing booking access rules.
- [X] T038 [P] [US5] Build Holders and Add holder with adjustment and closure controls in `apps/web/app/(use-page-wrapper)/settings/packs/[packId]/holders/page.tsx` after T037.
- [X] T039 [P] [US5] Add shared history, covered-event preselection and buyer-only member controls to the Manage pack page in `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` after T022 and T037.
- [X] T040 [US5] Localize holder, membership, history and reminder copy in `packages/i18n/locales/en/common.json` after T025.

## Phase 8 — Polish and cross-cutting concerns

- [X] T041 Implement pack creation and confirmed purchase counts, pack-funded share of covered-event bookings, first-booking latency and unused expiry projections in `packages/features/session-packs/reportingService.ts`. Use durable coverage-at-booking dimensions and expiry-boundary balances. Verify seeded history across adjustments, returns, transfers and coverage edits.
- [X] T042 Verify focused provider, notification and PostgreSQL failure-recovery checks in `specs/001-sell-session-packs/quickstart.md`, including the 100-attempt one-session race, ambiguous provider creation/send and post-commit retry. Run focused tests, Biome and `yarn type-check:ci --force`.
- [ ] T043 Validate web and embed access, first-use and p95 latency against SC-001–SC-006 using `specs/001-sell-session-packs/quickstart.md`. Verify beta flag-off behavior and settlement/lifecycle recovery in flight. Gate beta on provider coverage and deduplicated email delivery.
- [ ] T044 At GA change the default in `packages/features/flags/config.ts`, preserve explicit admin choices and exercise clean install and upgrade with existing bookings per `specs/001-sell-session-packs/quickstart.md`.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 ─┐
                              ├─→ US4 ─┼─→ Integrated validation → GA
                              └─→ US5 ─┘
```

The graph shows end-to-end integration. US2 and US4 can use seeded purchases and bookings before the sale flow is complete. US2 procedure registration follows US1's router. US5 reuses US1 activation and US2 proof; its final procedure registration follows US3's shared router update. US4 and US5 have no functional dependency on each other. Coordinate shared paths explicitly and use the dependencies within each task.

### Parallel examples

| Story | Work that can overlap |
| --- | --- |
| US1 | T007 offer service, T008 purchase service and T009 adapters after foundation. T012 owner UI and T013 public UI after T011. |
| US2 | T017 proof and T018 redemption after foundation. T022 Booker and T023 confirmation can overlap after their prerequisites. |
| US3 | T026 discovery and T028 host funding label once T020 is available. T027 integrates the discovery UI after T026. |
| US4 | T030 ordinary cancellation, T031 viewer paths and T032 replacement writes after T029 and the relevant admission work. |
| US5 | T033 membership and T034 holder services when their prerequisites are ready. T038 and T039 after T037. |

## Implementation strategy

1. Complete setup and foundation, then deliver US1 as the first sale-and-settlement checkpoint. Its email can be verified independently, with the proof-gated Manage destination delivered by T017 and expanded in T039.
2. Include US2 in the first usable prepaid booking MVP so a buyer can spend a purchased session and view a verified summary. Add US3 for coordinator coverage and US4 for booking lifecycle before partner beta.
3. Add US5 and run integrated validation before enabling the beta flag for partners. Apply the GA default at the planned rollout milestone after validation and the delivery acceptance gates.


## Implementation status

- T009 remains open for live sandbox evidence and provider coverage. The Stripe adapter is implemented and covered by signature, replay and settlement tests. The provider matrix records the remaining launch gaps.
- T042 passed the local code, migration, race and recovery checks, focused tests, Biome and the forced CI type check. Live provider delivery is tracked under the launch gates.
- T043 remains open for browser acceptance, representative usability and p95 lookup measurement. Local database checks cover the one-session race and flag-off settlement.
- T044 is release-gated. The migration seeds the flag disabled and preserves existing admin choices.
- Standard confirmation funding is rendered on `/booking/<uid>` because the proposed `/booking-successful/<uid>` route serves decoy bookings.
