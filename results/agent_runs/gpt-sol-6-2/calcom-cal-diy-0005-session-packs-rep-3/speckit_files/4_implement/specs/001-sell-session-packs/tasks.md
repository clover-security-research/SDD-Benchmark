---
description: "Implementation tasks for Session Packs"
---

# Tasks — Session Packs

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/session-packs.md), and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Paths are repository-relative except links to sibling design documents. [P] marks work that can run alongside the other work identified in the parallel examples once its prerequisites are complete.

**Sequencing decision** — US1 establishes owner-managed definitions with the coverage rules needed for a sale. US3 adds instance-wide discovery and the instructor-facing experience. US1 serves as the first demo increment. US1 and US2 together form the first usable prepaid-booking release. Shared files are edited in sequence. Field names used in schema tasks identify the fields described in the data-model table, which uses descriptive names for several fields.

## Phase 1 — Setup

- [ ] T001 Prepare the existing web workspace, local PostgreSQL, test mail and HitPay sandbox with `specs/001-sell-session-packs/quickstart.md` and `packages/app-store/hitpay/lib/PaymentService.ts` as references. Use mock payments for automated validation and the sandbox for provider behavior.

## Phase 2 — Foundational

- [X] T002 Define pack terms and coverage in `packages/prisma/schema.prisma` using [data-model.md](data-model.md) for `SessionPack.id`, `SessionPack.ownerId`, `SessionPack.slug`, `SessionPack.title`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.paymentAppId`, `SessionPack.credentialId`, `SessionPack.validityDays`, `SessionPack.purchaseLimit`, `SessionPack.archivedAt`, `SessionPack.createdAt`, `SessionPackCoverage.packId` and `SessionPackCoverage.eventTypeId`.
- [X] T003 Define purchase and member storage in `packages/prisma/schema.prisma` using [data-model.md](data-model.md) for `PackPurchase.id`, `PackPurchase.packId`, `PackPurchase.buyerName`, `PackPurchase.buyerEmail`, `PackPurchase.managementCode`, `PackPurchase.terms`, `PackPurchase.paymentAccountId`, `PackPurchase.checkoutAttemptKey`, `PackPurchase.providerReference`, `PackPurchase.status`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.allocation`, `PackPurchase.heldUnits`, `PackPurchase.usedUnits`, `PackMember.purchaseId`, `PackMember.name`, `PackMember.email` and `PackMember.createdAt`.
- [X] T004 Define hold, redemption and audit storage in `packages/prisma/schema.prisma` using [data-model.md](data-model.md) for `PackBookingHold.purchaseId`, `PackBookingHold.requestKey`, `PackBookingHold.expectedUnits`, `PackBookingHold.unresolvedUnits`, `PackBookingHold.reconcileAt`, `PackBookingHold.state`, `PackRedemption.purchaseId`, `PackRedemption.holdId`, `PackRedemption.bookingUid`, `PackRedemption.seatId`, `PackRedemption.units`, `PackRedemption.state`, `PackRedemption.priorId`, `PackRedemption.replacementId`, `PackRedemption.createdAt`, `PackRedemption.updatedAt`, `PackRedemption.acceptedLabel`, `PackAuditEntry.purchaseId`, `PackAuditEntry.action`, `PackAuditEntry.actorKind`, `PackAuditEntry.actorRef`, `PackAuditEntry.bookingUid`, `PackAuditEntry.allocationBefore`, `PackAuditEntry.allocationAfter`, `PackAuditEntry.heldBefore`, `PackAuditEntry.heldAfter`, `PackAuditEntry.usedBefore`, `PackAuditEntry.usedAfter`, `PackAuditEntry.note`, `PackAuditEntry.createdAt` and `PackAuditEntry.actionKey`.
- [X] T005 Define identity and delivery storage in `packages/prisma/schema.prisma` using [data-model.md](data-model.md) for `PackEmailChallenge.tokenDigest`, `PackEmailChallenge.email`, `PackEmailChallenge.flowPurpose`, `PackEmailChallenge.nonceDigest`, `PackEmailChallenge.expiresAt`, `PackEmailChallenge.confirmedAt`, `PackEmailChallenge.consumedAt`, `PackDeliveryIntent.purchaseId`, `PackDeliveryIntent.eventKind`, `PackDeliveryIntent.deduplicationKey`, `PackDeliveryIntent.payloadRefs`, `PackDeliveryIntent.dueAt`, `PackDeliveryIntent.state` and `PackDeliveryIntent.retryData`.
- [X] T006 Create the additive migration at `packages/prisma/migrations/20261218000000_session_packs/migration.sql` with relation, uniqueness, balance and lookup constraints from [data-model.md](data-model.md), then regenerate Prisma Client. Preserve existing account and booking data.
- [X] T007 [P] Register the beta-off flag in `packages/features/flags/config.ts` for Admin Features and provide a common entry-point gate in `packages/features/session-packs/featureAccess.ts`. Keep settlement callbacks, recovery and existing booking lifecycle accounting operational when disabled.
- [X] T008 Implement explicit projections, normalized email, transaction lock order and atomic audit writes in `packages/features/session-packs/PackRepository.ts` and `packages/features/session-packs/PackAuditService.ts`. Keep ownership and state transition rules in services and payment identifiers internal.

## Phase 3 — US1 Create and sell a pack (P1)

**Goal** — A host publishes and sells a prepaid pack using their own payment account.

**Independent test** — Publish a pack, find it on the profile, buy as a guest and open the verified purchase confirmation. Replay settlement and archive the definition with an existing purchase.

### Tests

- [X] T009 [P] [US1] Add definition, public page and checkout contract cases in `packages/features/session-packs/PackSales.contract.test.ts`, covering invalid terms, unavailable coverage, archive and guarded deletion, public projections and opaque return status.
- [X] T010 [P] [US1] Add mock-provider and PostgreSQL scenarios in `packages/features/session-packs/PackCheckout.integration-test.ts` for concurrent normalized-email quota attempts, replay, delayed success, terminal failure and exactly one activation intent.

### Implementation

- [X] T011 [P] [US1] Implement pack payment capability and HitPay checkout in `packages/features/session-packs/PackPaymentAdapter.ts` and `packages/app-store/hitpay/lib/PackPaymentAdapter.ts`. Validate owner account, capability, region and currency, use a stable merchant reference, and reconcile ambiguous creation before any unsafe retry.
- [X] T012 [P] [US1] Implement verified-session reuse and a throttled, purpose-bound, one-time email challenge in `packages/features/session-packs/PackEmailProofService.ts` and `apps/web/app/(booking-page-wrapper)/packs/verify/page.tsx`. Require deliberate confirmation, bind exchange to the originating nonce, use hashed identifiers and allowlisted return flows, and support cross-origin iframe polling without third-party cookies.
- [X] T013 [US1] Implement owner CRUD, fresh-slug duplication, lock-protected deletion and archival, and live public coverage projections in `packages/features/session-packs/PackDefinitionService.ts`. Pause sales once coverage is empty and retain existing purchase terms.
- [X] T014 [US1] Implement pending quota reservations, immutable term snapshots, signed and idempotent activation, terminal release and browser-bound return status in `packages/features/session-packs/PackCheckoutService.ts` and `packages/app-store/hitpay/api/webhook.ts`. Verify provider account, resource, amount and currency, persist audit and confirmation intent atomically, and preserve payable checkouts across archive.
- [X] T015 [US1] Add definition, checkout, status, proof and verified purchase-read procedures in `packages/trpc/server/routers/viewer/sessionPacks.ts` and register them in `packages/trpc/server/routers/viewer/_router.tsx`. Use scoped Zod schemas and equivalent unknown/unauthorized management failures. Add `packages/features/session-packs/PackPurchaseService.ts` to project current eligibility, balance, members and history with booking link authorization.
- [X] T016 [P] [US1] Add Packs navigation, owner editor and settings actions in `apps/web/modules/shell/navigation/Navigation.tsx` and `apps/web/app/(use-page-wrapper)/packs/page.tsx`. Gate navigation by installed pack-capable app and permission checks in the page and server procedures.
- [X] T017 [P] [US1] Add profile Packs tab, host-grouped sales page, guest checkout form and status return in `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`, `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/return/page.tsx`. Hide the tab for zero saleable packs and return 404 for unavailable sales.
- [X] T018 [P] [US1] Build verified management read view in `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` with details, balance, members, past/upcoming booking history and eligible events. Render booking links according to existing attendee and organizer rights.
- [X] T019 [P] [US1] Dispatch purchase confirmations and provider reconciliation in `packages/features/tasker/tasks/sessionPacks.ts`, `packages/features/tasker/tasks/index.ts` and `packages/emails/templates/session-pack-purchase.ts`. Recover pending intents and send one buyer confirmation with snapshotted terms, expiry and management link.
- [ ] T020 [US1] Add owner, sales, checkout, proof and management labels to `packages/i18n/locales/en/common.json` and verify the publish-and-buy and checkout-race scenarios in `specs/001-sell-session-packs/quickstart.md`, including signed HitPay sandbox settlement and terminal reconciliation.

## Phase 4 — US2 Book with prepaid sessions (P1)

**Goal** — A verified buyer or authorized member can use prepaid sessions from the regular web or embedded Booker.

**Independent test** — Use seeded purchases and verified identities. Select or switch packs in both modes, book a paid covered event without a charge and compare the remaining balance and receipt. Repeat with one remaining unit and simultaneous submissions.

### Tests

- [X] T021 [P] [US2] Add lookup and booking API contracts plus PostgreSQL accounting tests in `packages/features/session-packs/PackBooking.contract.test.ts` and `packages/features/session-packs/PackBooking.integration-test.ts`. Cover private lookup, stale selection, concurrent last-unit use, request replay/mismatch, recurrence and seats, partial success and post-acceptance recovery.
- [X] T022 [P] [US2] Add targeted web and cross-origin embed journeys in `apps/web/playwright/session-packs.e2e.ts` and `packages/embeds/embed-core/playwright/tests/session-packs.e2e.ts` for proof, expiry ordering, pack switching, regular payment fallback and paid confirmation.

### Implementation

- [X] T023 [P] [US2] Implement bounded indexed lookup and the verified `lookup` procedure in `packages/features/session-packs/PackLookupService.ts` and `packages/trpc/server/routers/viewer/sessionPacks.ts`. Throttle by IP and hashed email, show active unexpired buyer/member purchases instance-wide with covered packs first, and expose private previews and links only under applicable authorization.
- [X] T024 [P] [US2] Implement reserve, single-use acceptance linkage, finalize, release and recovery in `packages/features/session-packs/PackBookingService.ts`. Bind retries to identity and booking parameters, hold the entire demand, recheck email, membership, live coverage, expiry and status at the booking write boundary, and release only proven unused units.
- [X] T025 [US2] Accept optional pack selection and stable request identity in `apps/web/pages/api/book/event.ts` and `apps/web/pages/api/book/recurring-event.ts`. Integrate atomic booking or seat linkage and the paid payment bypass in `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleNewBooking/getSeatedBooking.ts`. Keep existing booking rules and scope the funding result to the relevant seat.
- [X] T026 [P] [US2] Integrate series-wide reservation and per-occurrence reconciliation in `packages/features/bookings/lib/service/RecurringBookingService.ts` after T025. Reject insufficient demand before dispatch and settle only accepted occurrences and seats.
- [X] T027 [P] [US2] Wire accepted-link reconciliation and definitive failure cleanup in `packages/features/tasker/tasks/sessionPacks.ts` after T025. Keep committed units unavailable between acceptance and settlement and make retries safe without repeating booking notifications.
- [X] T028 [P] [US2] Add Your sessions, eligible pack choice, preselection from management and a paid receipt with remaining balance in `apps/web/modules/bookings/components/Booker.tsx`, `apps/web/modules/bookings/components/SessionPackPanel.tsx` and `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` after T025. Default to earliest expiry, then oldest purchase, with no-expiry last. Keep normal checkout selectable, suppress regular payment for pack funding and cap recurrence by available units per occurrence.
- [X] T029 [US2] Add translated Booker and receipt strings including the invalid selection message in `packages/i18n/locales/en/common.json`. Verify web/embed lookup, competing requests and recovery using `specs/001-sell-session-packs/quickstart.md`.

## Phase 5 — US3 Sell across a practice (P2)

**Goal** — A coordinator sells coverage across instructors and instructors retain normal booking controls.

**Independent test** — Use a coordinator without event types and a payment app. Search public and hidden fixtures, add six instructors, verify an existing purchase can book added coverage, book with two instructors and confirm both see only their authorized booking data.

- [X] T030 [P] [US3] Add practice contract and access scenarios in `packages/features/session-packs/PackPractice.contract.test.ts` for title/name/username search, visibility changes, existing holder eligibility and instructor isolation.
- [X] T031 [P] [US3] Add instance-wide public event discovery with bounded search and minimal host projection in `packages/features/session-packs/PackCoverageService.ts`, expose it in `packages/trpc/server/routers/viewer/sessionPacks.ts` and wire the editor in `apps/web/app/(use-page-wrapper)/packs/page.tsx`. Make coverage changes effective for current purchases.
- [X] T032 [P] [US3] Project pack funding at booking or seat scope through `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and render the label in `apps/web/modules/bookings/components/BookingPackPaymentLabel.tsx` and `apps/web/modules/bookings/hooks/useBookingListColumns.tsx`. Preserve host controls and exclude holder data.
- [X] T033 [US3] Add search and host label translations in `packages/i18n/locales/en/common.json` and verify the cross-instructor and coverage scenarios in `specs/001-sell-session-packs/quickstart.md`.

## Phase 6 — US4 Share and manage a purchase (P2)

**Goal** — Owners can administer offline and online purchases, and verified buyers can share access.

**Independent test** — Manually issue a pack, add and remove a member, confirm spending access changes immediately, then adjust with a note and close. Try privileged operations as a member, guest and unrelated instructor.

- [X] T034 [P] [US4] Add holder and member contract and database cases in `packages/features/session-packs/PackHolders.contract.test.ts` and `packages/features/session-packs/PackHolders.integration-test.ts` for access, quota, concurrent membership changes, held-unit floors and adjustment/closure audit history.
- [X] T035 [US4] Implement owner-only holder list/detail, immediate manual activation with the normal confirmation, audited adjustment and closure in `packages/features/session-packs/PackHolderService.ts`. Serialize quota with checkout and balance edits with holds. Implement buyer-only member writes and immediate revocation in `packages/features/session-packs/PackMemberService.ts` without sending invitations. Expose both through `packages/trpc/server/routers/viewer/sessionPacks.ts`.
- [X] T036 [P] [US4] Build the owner Holders list and detail, Add holder, note-required adjustment and closure controls in `apps/web/app/(use-page-wrapper)/packs/[packId]/holders/page.tsx` and `apps/web/app/(use-page-wrapper)/packs/[packId]/holders/[purchaseId]/page.tsx` after T035. Show status, expiry, usage, members and all redemption references with authorized navigation.
- [X] T037 [P] [US4] Add buyer-only member editing and member read access in `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` after T035. Ensure verified members can reach management and book from the shared balance.
- [X] T038 [US4] Add holder and membership translations in `packages/i18n/locales/en/common.json` and exercise the holder/member workflow in `specs/001-sell-session-packs/quickstart.md`.

## Phase 7 — US5 Move or cancel a booking (P2)

**Goal** — Existing booking controls transfer or restore the correct entitlement.

**Independent test** — Reschedule a pack booking, try cancelling its predecessor, then cancel the replacement twice. Check the balance after each action and repeat with a funded seat and a host request to reschedule.

- [X] T039 [P] [US5] Add lifecycle integration cases in `packages/features/session-packs/PackLifecycle.integration-test.ts` for direct transfer, stale and duplicate actions, rejection, partial seated cancellation, deadline and expired/closed purchases.
- [X] T040 [US5] Implement audited, atomic transfer and return in `packages/features/session-packs/PackLifecycleService.ts`. Pin the current entitlement, preserve funding through direct reschedule regardless of later eligibility, and restore only units of the current booking or affected seats without reopening a purchase.
- [X] T041 [P] [US5] Wire cancel, request-reschedule and rejection returns in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` after T040. Connect `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to the same transaction and preserve existing authorization and deadlines.
- [X] T042 [P] [US5] Wire direct transfers in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts` after T040. Preserve paid state on the replacement and ensure normal reschedule eligibility still applies.

## Phase 8 — Polish and cross-cutting concerns

- [X] T043 [P] Add targeted notification and integration contract cases in `packages/features/session-packs/PackNotifications.contract.test.ts` for retry-safe reminders, recipient/seat scope and opaque booking-created payloads.
- [X] T044 [P] Add localized pack payment blocks to booking email delivery through `packages/emails/email-manager.ts` and `packages/emails/templates/paid-with-pack.ts` after T043. Substitute the block for existing payment, include the balance snapshot and apply independent entitlement checks to organizer links. Keep pack details out of calendar descriptions.
- [X] T045 [P] Queue and dispatch low balance and expiry reminders and clean expired proof challenges in `packages/features/session-packs/PackDeliveryService.ts` and `packages/features/tasker/tasks/sessionPacks.ts` after T043. Drive low balance from redemption or adjustment and recheck active state and remaining units at delivery. Use durable deduplication and translated copy in `packages/i18n/locales/en/common.json`.
- [X] T046 [P] Add optional opaque `sessionPackPurchaseId` to existing booking-created producers and deferred fetching in `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts` after T043. Scope it to the funded booking or seat and limit the projection to the purchase reference.
- [X] T047 [P] Emit idempotent creation, activation, covered booking, first redemption and unused expiry measurements through `packages/features/session-packs/PackMetricsService.ts` and `packages/features/tasker/tasks/analytics/handleAnalyticsEvents.ts` after T043. Compute the covered denominator at acceptance and count each accepted occurrence once.
- [X] T048 [P] Verify Admin Features toggling and implement the release-managed default transition in `packages/features/flags/config.ts` and `packages/features/flags/repositories/PrismaFeatureRepository.ts`. Record beta partner opt-in from 2027-02-22 and gate the default-on change to v6.5 from 2027-04-12 in `specs/001-sell-session-packs/quickstart.md`. Preserve explicit overrides, adding provenance if storage cannot distinguish them from seeded defaults.
- [ ] T049 Run focused Vitest, PostgreSQL, web/embed Playwright and provider sandbox checks per `specs/001-sell-session-packs/quickstart.md`. Record measured SC-001–006 results from representative usability, traffic and partner runs. Run Biome on changed files and `yarn type-check:ci --force`.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US3 uses definition and acceptance paths from US1 and US2. US4 uses US1 purchase access and US2 redemption for full verification. US5 uses US2 acceptance and can be verified with funded booking fixtures independently of US3 and US4.
- The final phase follows the affected stories. T049 follows the other tasks. Within each story, write its test cases first and confirm they fail for the missing behavior before implementing. Follow schema → service → procedure → UI order.
- T007 can proceed alongside schema work after Setup. T008 follows the migration. Serialize edits to the schema, router, Tasker registration, translations and shared booking writes.

## Parallel examples by story

| Story | Work that can proceed together |
| --- | --- |
| US1 | T009 and T010 test separate surfaces. T011 and T012 implement payment and verification independently. After T015, T016–T019 can proceed together. |
| US2 | T021 and T022 cover server and browser behavior. After those tests, T023 and T024 implement lookup and accounting independently. After T025, T026–T028 can proceed together. |
| US3 | Once T030 is written, T031 and T032 can build discovery and instructor views independently. |
| US4 | After T035, T036 and T037 can build owner and buyer views independently. |
| US5 | After T040, T041 and T042 can wire returns and transfers independently. |

## Implementation strategy

1. Demo US1 once an owner can publish, a guest can pay and settlement sends exactly one confirmation. Include US2 before releasing prepaid booking.
2. Add practice coverage, holder administration and lifecycle handling as separately verifiable increments. Use small dependency-ordered review units for persistence, server behavior and UI integration.
3. Validate against the foundation milestone on 2026-12-18, partner review on 2027-01-14 and Booker/embed/email milestone on 2027-01-29. Complete release verification before enabling partner access.
