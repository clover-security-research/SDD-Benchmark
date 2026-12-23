---
description: "Task list for implementing Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/pack-interfaces.md](contracts/pack-interfaces.md)

**Tests**: No test-writing tasks are included because the feature specification does not explicitly request them. Independent test criteria below describe how each story can be validated.

**Organization**: Tasks are grouped by user story so offer sales, booking redemption, sharing, lifecycle management, and notifications can be delivered incrementally.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches different files and has no incomplete-task dependency.
- **[Story]**: User story label from `spec.md`.
- Every implementation task names the files or repository paths it changes.

## Phase 1: Setup

**Purpose**: Establish the feature package structure used by the service, repository, payment, and email layers.

- [X] T001 Create `packages/features/session-packs/package.json` and the `services/`, `repositories/`, `payment/`, and `emails/` source directories following the existing feature-package conventions.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add persistence and the global feature gate required by every story.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T002 Add `PackOffer`, `PackOfferEventType`, and `PackPurchase` models, relations, unique constraints, and indexes to `packages/prisma/schema.prisma`, with the migration in `packages/prisma/migrations/<timestamp>_session_packs/migration.sql`; use [data-model.md](data-model.md) as the canonical definition for `PackOffer.id`, `PackOffer.ownerUserId`, `PackOffer.ownerTeamId`, `PackOffer.createdByUserId`, `PackOffer.slug`, `PackOffer.title`, `PackOffer.description`, `PackOffer.sessionCount`, `PackOffer.price`, `PackOffer.currency`, `PackOffer.validityDays`, `PackOffer.paymentAppId`, `PackOffer.purchaseLimitPerEmail`, `PackOffer.status`, `PackOffer.createdAt`, `PackOffer.updatedAt`, `PackOfferEventType.offerId`, `PackOfferEventType.eventTypeId`, `PackPurchase.id`, `PackPurchase.offerId`, `PackPurchase.buyerName`, `PackPurchase.buyerEmail`, `PackPurchase.sessionCount`, `PackPurchase.remainingSessions`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.expiresAt`, `PackPurchase.status`, `PackPurchase.managementTokenHash`, `PackPurchase.paymentAppId`, `PackPurchase.providerPurchaseId`, `PackPurchase.paymentData`, `PackPurchase.createdAt`, `PackPurchase.activatedAt`, `PackPurchase.closedAt`, `PackPurchase.lowBalanceNoticeSentAt`, and `PackPurchase.expiryNoticeSentAt`.
- [X] T003 Add `PackMember`, `PackRedemption`, and `PackSessionLedgerEntry` models, relations, unique constraints, and indexes to `packages/prisma/schema.prisma`, and include them in `packages/prisma/migrations/<timestamp>_session_packs/migration.sql`; use [data-model.md](data-model.md) as the canonical definition for `PackMember.id`, `PackMember.purchaseId`, `PackMember.name`, `PackMember.email`, `PackMember.createdAt`, `PackRedemption.id`, `PackRedemption.purchaseId`, `PackRedemption.bookingUid`, `PackRedemption.unitKey`, `PackRedemption.eventTypeId`, `PackRedemption.eventTitle`, `PackRedemption.attendeeName`, `PackRedemption.attendeeEmail`, `PackRedemption.startTime`, `PackRedemption.endTime`, `PackRedemption.createdAt`, `PackSessionLedgerEntry.id`, `PackSessionLedgerEntry.purchaseId`, `PackSessionLedgerEntry.kind`, `PackSessionLedgerEntry.delta`, `PackSessionLedgerEntry.idempotencyKey`, `PackSessionLedgerEntry.bookingUid`, `PackSessionLedgerEntry.note`, `PackSessionLedgerEntry.actorUserId`, and `PackSessionLedgerEntry.createdAt`.
- [X] T004 Register the globally disabled-by-default `session-packs` flag in `packages/features/flags/config.ts`, seed its `RELEASE` feature row in `packages/prisma/migrations/<timestamp>_session_packs/migration.sql`, and run `yarn prisma generate` from `packages/prisma/schema.prisma` after the migration is defined; do not edit generated files directly.

**Checkpoint**: Feature package skeleton, persistence, and global flag are ready; user-story work can begin.

---

## Phase 3: User Story 1 - Create and sell a pack (Priority: P1) 🎯 MVP

**Goal**: Let an authorized host or practice coordinator publish a pack offer, take an online or manually recorded sale, and make the active offer publicly discoverable.

**Independent Test**: Create an offer covering public event types, publish it, complete a successful provider checkout and separately record a manual sale; verify both purchases have an active balance and private management link. Archive the offer and confirm it disappears from public sales while existing purchases remain usable.

### Implementation for User Story 1

- [X] T005 [US1] Implement offer, purchase, member, redemption, and session-ledger repositories with explicit Prisma `select`s in `packages/features/session-packs/repositories/PackOfferRepository.ts`, `packages/features/session-packs/repositories/PackPurchaseRepository.ts`, `packages/features/session-packs/repositories/PackMemberRepository.ts`, `packages/features/session-packs/repositories/PackRedemptionRepository.ts`, and `packages/features/session-packs/repositories/PackSessionLedgerRepository.ts`.
- [X] T006 [US1] Implement offer validation and lifecycle rules in `packages/features/session-packs/services/PackOfferService.ts`, including owner/team authorization, supported payment option checks, public event eligibility, duplicate slug handling, archive behavior, and preventing deletion after purchases.
- [X] T007 [US1] Add authenticated host procedures for creating, editing, duplicating, archiving, deleting offers, and recording manual purchases in `packages/trpc/server/routers/viewer/sessionPacks/packOffers.ts` and `packages/trpc/server/routers/viewer/sessionPacks/packPurchases.ts`.
- [X] T008 [P] [US1] Implement public offer reads, purchase-limit checks, and pending purchase creation in `packages/features/session-packs/services/PackPurchaseService.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/offers.ts`, and `packages/trpc/server/routers/publicViewer/sessionPacks/purchases.ts`.
- [X] T009 [US1] Implement the pack-specific payment adapter and idempotent pending-to-active callback in `packages/features/session-packs/payment/PackCheckoutService.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/checkout.ts`; create a random management bearer token at activation, persist only its keyed hash via `packages/features/session-packs/services/PackManagementLinkService.ts`, make its raw value available only to the confirmation message, create no booking `Payment` row, and never expose credential keys or raw tokens in API responses.
- [X] T010 [P] [US1] Build the public pack sales page and owner profile Packs section in `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`, displaying covered events grouped by practitioner and collecting buyer name/email for checkout.
- [X] T011 [P] [US1] Build host offer and manual-sale management screens in `apps/web/app/(use-page-wrapper)/(main-nav)/session-packs/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/session-packs/OfferEditor.tsx`, and `apps/web/app/(use-page-wrapper)/(main-nav)/session-packs/ManualPurchaseForm.tsx`, adding their English UI strings to `packages/i18n/locales/en/common.json`.
**Checkpoint**: A host can publish and manage an offer; a buyer can purchase online or be entered by the host as a manual sale.

---

## Phase 4: User Story 2 - Book using a pack (Priority: P1)

**Goal**: Identify eligible packs during booking and atomically use one session instead of charging the event price.

**Independent Test**: Use a buyer email with an active pack to book a covered paid event. Verify that one session is debited, no second event charge is created, normal confirmation and verification rules still apply, and the displayed balance is updated. Repeat with multiple seats and recurring occurrences, then race two bookings for the final session and verify no overspend. For an uncovered or exhausted pack, verify ordinary payment remains available.

### Implementation for User Story 2

- [X] T012 [US2] Implement email-normalized pack availability lookup and typed unavailability reasons in `packages/features/session-packs/services/PackAvailabilityService.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts`; return only matching holder/member entitlements and the fields defined in `contracts/pack-interfaces.md`.
- [X] T013 [US2] Implement transactional single-booking redemption in `packages/features/session-packs/services/PackRedemptionService.ts` and integrate it with `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; revalidate flag, event, email authorization, purchase state, expiry, and balance in the booking transaction, append an idempotent ledger entry, and skip event charge creation.
- [X] T014 [US2] Integrate pack redemption into `packages/features/bookings/lib/service/RecurringBookingService.ts` and the existing seat persistence integration in `packages/features/bookings/lib/service/RegularBookingService.ts` so the full requested occurrence and seat count is reserved against available balance before creation and partial failures are compensated idempotently.
- [X] T015 [US2] Add pack lookup and selection to the browser booking UI under `packages/features/bookings/Booker/components/SessionPackSelector.tsx` and `apps/web/modules/embed/components/SessionPackSelector.tsx`; default to the eligible purchase expiring first, show balance/upcoming bookings, allow ordinary payment, and remove the event charge when a pack is selected.
- [X] T016 [US2] Add translated, user-displayable pack booking errors and selection strings to `packages/i18n/locales/en/common.json` and connect them to the browser and embedded booking components.

**Checkpoint**: Holder bookings consume one unit per occurrence or seat, concurrent attempts cannot spend the same session, and non-pack booking flows retain their existing behavior.

---

## Phase 5: User Story 3 - Share a balance across people and practitioners (Priority: P2)

**Goal**: Let a holder authorize up to five email-identified members to use the same balance across selected practitioners.

**Independent Test**: Create an offer spanning event types owned by multiple practitioners, add a member through the private management link, and book different covered events as the holder and member. Verify both debit the same balance, removing the member blocks later use, and a sixth member is rejected.

### Implementation for User Story 3

- [X] T017 [US3] Implement bearer-token authorization for management-link reads and mutations in `packages/features/session-packs/services/PackManagementLinkService.ts`, verifying the supplied token against its stored keyed hash without logging or returning the raw token.
- [X] T018 [US3] Implement member add/remove operations in `packages/features/session-packs/services/PackMemberService.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/members.ts`; normalize email for matching, enforce unique current member emails and a maximum of five members transactionally, and allow mutation only to the bearer-link holder.
- [X] T019 [US3] Add member management controls and a covered-event booking entry point to `apps/web/app/(booking-page-wrapper)/pack-management/[token]/page.tsx`, ensuring member emails receive no invitation and member users cannot edit the member list.
- [X] T020 [US3] Extend the host offer editor in `apps/web/app/(use-page-wrapper)/(main-nav)/session-packs/OfferEditor.tsx` to select eligible public event types across authorized practitioners and explain/group practitioner coverage on the sales page.

**Checkpoint**: A holder and up to five current members can share a pack balance across its covered practitioners.

---

## Phase 6: User Story 4 - Manage bookings and pack balances (Priority: P2)

**Goal**: Preserve session accounting through booking changes and give holders and hosts useful purchase and redemption history.

**Independent Test**: Reschedule one pack booking and cancel another as both a client and host. Verify rescheduling carries one redemption, successful cancellation returns exactly one session, repeated cancellation does not double-return it, expiry does not invalidate upcoming bookings, and holder/host views show current balances and retained history.

### Implementation for User Story 4

- [X] T021 [US4] Carry pack redemptions to replacement bookings and return sessions only after successful cancellation in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`; make returns idempotent and preserve redemption snapshots after booking deletion.
- [X] T022 [US4] Implement holder management-link reads for offer terms, balance, expiry, members, past/upcoming redemption snapshots, and valid booking links in `packages/features/session-packs/services/PackPurchaseService.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/management.ts`.
- [X] T023 [US4] Implement host purchase listing, close-purchase, and documented balance-adjustment procedures in `packages/features/session-packs/services/PackPurchaseService.ts` and `packages/trpc/server/routers/viewer/sessionPacks/purchases.ts`; require a non-empty adjustment note and record actor, balance, and ledger movement atomically.
- [X] T024 [US4] Build holder purchase history and host purchase/redemption management views in `apps/web/app/(booking-page-wrapper)/pack-management/[token]/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/session-packs/purchases/page.tsx`, including close and adjustment actions for authorized hosts.

**Checkpoint**: Reschedules, cancellations, expiry, closure, and adjustments keep ledger and balance consistent while preserving existing bookings and history.

---

## Phase 7: User Story 5 - Receive pack and booking updates (Priority: P3)

**Goal**: Send purchase confirmations, pack-aware booking communications, and deduplicated balance and expiry reminders.

**Independent Test**: Activate an online or manual purchase, make a pack booking that leaves one session, and run the seven-day expiry reminder condition. Verify the buyer receives the correct message and working management link once per trigger, including after retries.

### Implementation for User Story 5

- [X] T025 [US5] Implement idempotent purchase confirmation message construction and dispatch for online and manual activation in `packages/features/session-packs/emails/PackPurchaseConfirmation.ts` and `packages/features/session-packs/services/PackPurchaseService.ts`.
- [X] T026 [US5] Add pack name, remaining balance, and management link to booking communications in `packages/features/bookings/lib/onBookingEvents/PackBookingNotification.ts` and the builder `packages/features/session-packs/emails/PackBookingDetails.ts`.
- [X] T027 [US5] Implement the daily low-balance and seven-day expiry task in `packages/features/session-packs/services/PackNotificationService.ts` and `packages/features/session-packs/tasks/send-pack-notifications.ts`; persist or atomically claim notification sent markers so callback/task retries cannot duplicate notices.
- [X] T028 [US5] Add translated email subjects and content for purchase confirmations, pack booking details, low-balance notices, and expiry reminders to `packages/i18n/locales/en/common.json`, `packages/features/session-packs/emails/PackPurchaseConfirmation.ts`, and `packages/features/session-packs/emails/PackReminder.ts`.

**Checkpoint**: Purchase and booking messages carry current pack context; low-balance and expiry notices are sent once per eligible purchase.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the feature gate, security boundaries, and supported web/embed paths remain consistent across stories.

- [X] T029 [P] Verify the `session-packs` feature flag is enforced server-side in `packages/trpc/server/routers/viewer/sessionPacks/packOffers.ts`, `packages/trpc/server/routers/viewer/sessionPacks/packPurchases.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/offers.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/purchases.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/checkout.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/members.ts`, `packages/trpc/server/routers/publicViewer/sessionPacks/management.ts`, `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`, and `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`; direct requests while disabled must not expose offers or start purchases.
- [X] T030 Review Prisma queries in `packages/features/session-packs/repositories/PackOfferRepository.ts`, `packages/features/session-packs/repositories/PackPurchaseRepository.ts`, and `packages/features/session-packs/repositories/PackRedemptionRepository.ts`, `packages/features/session-packs/repositories/PackMemberRepository.ts`, and `packages/features/session-packs/repositories/PackSessionLedgerRepository.ts` for explicit `select`s; review `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/management.ts` to ensure public responses never expose `managementTokenHash`, raw bearer tokens, payment credential keys, provider secrets, or unrelated buyer/member details.
- [X] T031 Walk the public, host, booking, cancellation/reschedule, and embedded scenarios in `specs/001-session-packs/quickstart.md` and resolve any implementation gaps in their owning files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the feature package paths.
- **Foundational (Phase 2)**: T002, T003, and T004 depend on T001 and block all user stories. T004 generates Prisma types after T002 and T003.
- **User Stories (Phase 3+)**: User Story 1 can begin after Phase 2. User Story 2 requires the offer/purchase persistence and activation services from User Story 1. User Story 3 relies on purchase management links from User Story 1 and booking lookup/redemption from User Story 2. User Story 4 relies on redemptions from User Story 2. User Story 5 relies on activation from User Story 1 and booking integration from User Story 2.
- **Polish (Phase 8)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **User Story 2 (P1)**: Starts after T005–T009 establish the repositories, offer/purchase services, and checkout lifecycle; no dependency on the User Story 1 UI completion.
- **User Story 3 (P2)**: Starts after T017–T019 establish management-link and member operations, and after User Story 2 lookup/redemption are available; its cross-practitioner editor extends User Story 1 offer management.
- **User Story 4 (P2)**: Starts after User Story 2 has persisted redemptions; it adds lifecycle transitions and management views.
- **User Story 5 (P3)**: Starts after purchase activation and booking redemption are available from User Stories 1 and 2.

### Parallel Opportunities

- Within User Story 1, T008 and T010/T011 can proceed in parallel after T005/T006 establish service contracts; T007 and T009 depend on the relevant service contracts.
- Within User Story 2, T012 availability lookup can proceed alongside T014 recurring/seat integration after the shared redemption contract is agreed; T015 UI work can start against T012's contract and finish with T013.
- Within User Story 3, T017 and T020 touch separate service and UI files and can proceed in parallel after User Story 1's purchase and offer structures exist.
- Within User Story 4, T021 lifecycle integration, T022 holder reads, and T023 host operations can proceed in parallel after User Story 2 redemptions exist.
- Within User Story 5, T025 purchase emails and T026 booking email context touch separate message paths and can proceed in parallel; T027 reminder scheduling is independent once purchase lifecycle fields are available.
- T029–T031 are separate review/validation activities after the feature surfaces are implemented.

---

## Parallel Example: User Story 1

```text
After offer and purchase service contracts are defined:
- T008: Implement public offer reads and pending purchase operations in PackPurchaseService.ts and publicViewer sessionPacks procedures.
- T010: Build the public offer sales page and owner profile Packs section.
- T011: Build host offer and manual-sale management screens.
```

## Parallel Example: User Story 4

```text
After User Story 2 redemption persistence is available:
- T021: Integrate idempotent redemption carry-forward and returns in booking lifecycle files.
- T022: Implement holder purchase and redemption reads.
- T023: Implement host close and balance adjustment procedures.
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2, including the schema, migration, generated client types, and disabled-by-default feature flag.
2. Complete User Story 1 to create/publish offers, take online and manual sales, and archive offers.
3. Validate the independent test for User Story 1, including pending payment and callback idempotency.
4. Continue with User Story 2 to deliver the core pack-funded booking path.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1 as the first usable host and sales increment.
3. Deliver User Story 2 as the booking redemption increment.
4. Add shared access (User Story 3), balance management (User Story 4), then communications (User Story 5).
5. Complete Phase 8 against the quickstart scenarios before considering the feature complete.

## Notes

- `[P]` marks tasks that can be performed independently in different files after their stated prerequisites are met.
- `[US#]` labels map story work directly to the five user stories in `spec.md`.
- Data-model constraints are cited in the schema tasks using each exact `Entity.field` name from `data-model.md`.
- Do not modify generated Prisma files directly; regenerate them through the repository workflow.
