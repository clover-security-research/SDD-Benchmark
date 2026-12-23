---
description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/003-session-packs/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md), [research.md](research.md), [contracts/session-packs.md](contracts/session-packs.md), [quickstart.md](quickstart.md)

**Tests**: Focused automated validation is described in [quickstart.md](quickstart.md); story test tasks are included before implementation tasks.

**Organization**: Tasks are grouped by prioritized user story. Complete the shared schema and feature gate first; booking, holder, lifecycle, and reminder stories build on purchases and redemptions.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature module entry points used by the domain and API layers.

- [ ] T001 Create shared Session Packs domain types in `packages/features/session-packs/types.ts` for pack terms, purchase state, eligibility results, and balance activity inputs.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist the domain, enforce shared invariants, and gate every feature surface before story work begins.

- [ ] T002 Add Prisma models, relations, and enums in `packages/prisma/schema.prisma`; define fields per `data-model.md` for `SessionPack.id`, `SessionPack.ownerUserId`, `SessionPack.ownerTeamId`, `SessionPack.slug`, `SessionPack.title`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.status`, `SessionPack.createdAt`, `SessionPack.updatedAt`; `SessionPackEventType.sessionPackId`, `SessionPackEventType.eventTypeId`, `SessionPackEventType.createdAt`; `SessionPackPurchase.id`, `SessionPackPurchase.sessionPackId`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.normalizedBuyerEmail`, `SessionPackPurchase.sessionTotal`, `SessionPackPurchase.availableSessions`, `SessionPackPurchase.price`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDaysSnapshot`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.status`, `SessionPackPurchase.manageTokenHash`, `SessionPackPurchase.manageTokenCiphertext`, `SessionPackPurchase.paymentProvider`, `SessionPackPurchase.paymentCredentialId`, `SessionPackPurchase.externalCheckoutId`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.createdAt`, `SessionPackPurchase.updatedAt`; `SessionPackMember.id`, `SessionPackMember.purchaseId`, `SessionPackMember.name`, `SessionPackMember.email`, `SessionPackMember.normalizedEmail`, `SessionPackMember.createdAt`; `SessionPackRedemption.id`, `SessionPackRedemption.purchaseId`, `SessionPackRedemption.bookingId`, `SessionPackRedemption.bookingSeatId`, `SessionPackRedemption.status`, `SessionPackRedemption.createdAt`, `SessionPackRedemption.updatedAt`; `SessionPackActivity.id`, `SessionPackActivity.purchaseId`, `SessionPackActivity.action`, `SessionPackActivity.actorType`, `SessionPackActivity.actorId`, `SessionPackActivity.bookingId`, `SessionPackActivity.relatedBookingId`, `SessionPackActivity.redemptionId`, `SessionPackActivity.delta`, `SessionPackActivity.balanceBefore`, `SessionPackActivity.balanceAfter`, `SessionPackActivity.note`, `SessionPackActivity.idempotencyKey`, `SessionPackActivity.createdAt`; and `SessionPackReminder.id`, `SessionPackReminder.purchaseId`, `SessionPackReminder.reminderType`, `SessionPackReminder.triggerActivityId`, `SessionPackReminder.idempotencyKey`, `SessionPackReminder.status`, `SessionPackReminder.sentAt`.
- [ ] T003 Create the Session Packs migration in `packages/prisma/migrations/<timestamp>_session_packs/migration.sql` with the exactly-one-owner check, owner-scoped slug uniqueness, event-link/member/redemption/activity/reminder uniqueness and indexes, and database balance constraints; enforce constraints for `SessionPack.ownerUserId`, `SessionPack.ownerTeamId`, `SessionPack.slug`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, `SessionPackEventType.sessionPackId`, `SessionPackEventType.eventTypeId`, `SessionPackPurchase.normalizedBuyerEmail`, `SessionPackPurchase.sessionTotal`, `SessionPackPurchase.availableSessions`, `SessionPackPurchase.manageTokenHash`, `SessionPackPurchase.externalCheckoutId`, `SessionPackMember.normalizedEmail`, `SessionPackRedemption.bookingId`, `SessionPackRedemption.bookingSeatId`, and `SessionPackReminder.idempotencyKey` as specified in `data-model.md`; enforce the five-member limit in the service transaction.
- [ ] T004 Register the typed `session-packs` global flag in `packages/features/flags/config.ts`, seed it disabled for beta in `packages/prisma/migrations/<timestamp>_session_packs/migration.sql`, and add a shared server-side flag guard in `packages/features/session-packs/lib/featureGate.ts` for owner, public, holder, checkout, and booking operations.
- [ ] T005 Implement narrow Prisma projections and transaction-safe activity/idempotency primitives in `packages/features/session-packs/repositories/SessionPackRepository.ts` and `packages/features/session-packs/services/SessionPackActivityService.ts`; keep credential JSON and encrypted bearer-token material out of ordinary reads.

**Checkpoint**: Persistence, feature gating, and common audit primitives are available to each story.

---

## Phase 3: User Story 1 - Create and sell a pack (Priority: P1) 🎯 MVP

**Goal**: Let an authorized host or coordinator create and publish a pack, sell it through verified checkout or record an outside-service purchase, and expose its public sales page.

**Independent Test**: Create and publish a pack covering public events, complete a supported test-mode checkout (or add a manual purchase), and verify the sales page, active purchase balance, expiry, and buyer confirmation with a private Manage pack link.

### Tests for User Story 1

- [ ] T006 [P] [US1] Add service tests for pack validation, owner/team authorization, eligible-event search, edit/duplicate/archive/delete rules, and manual purchase snapshots in `packages/features/session-packs/services/SessionPackService.test.ts`.
- [ ] T007 [P] [US1] Add checkout fulfillment tests for pending state, provider verification, idempotent activation, expiry initialization, and one-time purchase confirmation in `packages/features/session-packs/services/SessionPackCheckoutService.test.ts`.

### Implementation for User Story 1

- [ ] T008 [US1] Implement owner-scoped pack persistence and public eligible-event queries with explicit selected fields in `packages/features/session-packs/repositories/SessionPackRepository.ts`.
- [ ] T009 [US1] Implement create, update, duplicate, archive, guarded delete, cross-practitioner event search, and manual active-purchase operations in `packages/features/session-packs/services/SessionPackService.ts`; preserve purchase term snapshots/current eligibility and issue a one-time private Manage token for manual purchases.
- [ ] T010 [US1] Expose authenticated owner procedures for `listMine`, `searchEligibleEventTypes`, `create`, `update`, `duplicate`, `archive`, `delete`, and `addManualPurchase` in `packages/trpc/server/routers/viewer/sessionPacks/index.ts` and register them in `packages/trpc/server/routers/viewer/index.ts`.
- [ ] T011 [US1] Define pack checkout initiation and server-side verification in `packages/types/PaymentService.d.ts`, then implement adapters in the existing provider services `packages/app-store/stripepayment/lib/PaymentService.ts`, `packages/app-store/btcpayserver/lib/PaymentService.ts`, `packages/app-store/alby/lib/PaymentService.ts`, `packages/app-store/hitpay/lib/PaymentService.ts`, and `packages/app-store/paypal/lib/PaymentService.ts` only for providers enabled for pack sales; never activate from a browser redirect or expose credential contents.
- [ ] T012 [US1] Create pending purchases with immutable terms, reuse the private Manage token issuer from `packages/features/session-packs/services/SessionPackService.ts`, store only its hash/encrypted delivery material, start checkout, and implement verified idempotent activation by stable provider reference in `packages/features/session-packs/services/SessionPackCheckoutService.ts`.
- [ ] T013 [US1] Send the buyer purchase confirmation with the private Manage pack URL after successful activation in `packages/emails/src/templates/SessionPackPurchaseEmail.tsx` and `packages/features/session-packs/services/SessionPackEmailService.ts`.
- [ ] T014 [US1] Build owner pack management for terms, eligible event selection, publish/edit/duplicate/archive/delete, and manual purchase entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/session-packs/page.tsx`; add all visible strings in `packages/i18n/locales/en/common.json`.
- [ ] T015 [US1] Add published-only public pack discovery and owner-scoped sale queries in `packages/trpc/server/routers/public/sessionPacks/index.ts`, then render the Packs tab and sale page with practitioner-grouped event types in `apps/web/app/(booking-page-wrapper)/[user]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`; add visible strings in `packages/i18n/locales/en/common.json`.

**Checkpoint**: An owner can publish a pack and a buyer can purchase it or receive a manually recorded active purchase.

---

## Phase 4: User Story 2 - Book using a pack (Priority: P1)

**Goal**: Let a buyer or member find eligible active packs during web or embedded booking, select one or continue with normal payment, and reserve one session per occurrence or seat without overspending.

**Independent Test**: Use a purchase associated with the entered email to book an eligible paid event; confirm correct pack ordering and balance, no event-level charge, one redemption per occurrence/seat, and no overspend under concurrent last-session attempts.

### Tests for User Story 2

- [ ] T016 [P] [US2] Add database-backed eligibility and concurrent last-session reservation tests in `packages/features/session-packs/services/SessionPackBookingService.test.ts`.
- [ ] T017 [P] [US2] Add recurring and seated booking integration coverage for session caps and one redemption per concrete occurrence or attendee seat in `packages/features/bookings/lib/sessionPacksBooking.integration-test.ts`.

### Implementation for User Story 2

- [ ] T018 [US2] Implement normalized-email eligibility lookup, current event-link checks, expiry/balance checks, and atomic redemption plus activity writes in `packages/features/session-packs/services/SessionPackBookingService.ts`.
- [ ] T019 [US2] Add the pack choice UI showing remaining sessions, expiry, upcoming pack bookings, soonest-expiry preselection, and a normal-payment option in `packages/features/bookings/components/SessionPackPicker.tsx`; expose the minimal lookup procedure in `packages/trpc/server/routers/public/sessionPacks/index.ts` and include the picker in `apps/web/app/(booking-page-wrapper)/[user]/[type]/page.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/[type]/embed/page.tsx`.
- [ ] T020 [US2] Integrate pack selection into regular booking creation in `packages/features/bookings/lib/service/RegularBookingService.ts`, revalidating and reserving within the booking transaction, bypassing event-level payment regardless of event price, and preserving confirmation, verification, notice, limit, and paid-booking semantics.
- [ ] T021 [US2] Cap recurring occurrences by available sessions and reserve one redemption per concrete occurrence in `packages/features/bookings/lib/service/RecurringBookingService.ts`.
- [ ] T022 [US2] Reserve one session per attendee seat in the seated booking transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`.
- [ ] T023 [US2] Include pack title, remaining balance, and Manage pack link in attendee and organizer booking confirmations in `packages/emails/src/templates/SessionPackBookingEmail.tsx` and `packages/features/bookings/components/SessionPackBookingConfirmation.tsx`.

**Checkpoint**: Eligible pack bookings bypass event-level payment and use transaction-safe reservations in regular, recurring, and seated flows.

---

## Phase 5: User Story 3 - Manage pack access and balance (Priority: P2)

**Goal**: Let holders review their purchase, manage up to five members, and let owners inspect, close, adjust, and audit purchases.

**Independent Test**: Open a purchase’s private management link, add and remove a member, confirm the member can book but cannot manage membership, and verify the owner can inspect the purchase and make a noted balance adjustment.

### Tests for User Story 3

- [ ] T024 [P] [US3] Add management-token scope, member-limit/duplicate-email, membership authorization, owner purchase-list, close, and noted adjustment tests in `packages/features/session-packs/services/SessionPackAccessService.test.ts`.

### Implementation for User Story 3

- [ ] T025 [US3] Implement purchase-scoped bearer-token verification and holder views containing terms, balance, expiry, membership, activity, and associated bookings in `packages/features/session-packs/services/SessionPackAccessService.ts` and `packages/trpc/server/routers/public/sessionPacks/index.ts`.
- [ ] T026 [US3] Implement holder add/remove-member operations with normalized case-insensitive email, duplicate rejection, a five-member transaction cap, and no member notification in `packages/features/session-packs/services/SessionPackMemberService.ts`.
- [ ] T027 [US3] Render the private Manage pack page and holder-only membership controls in `apps/web/app/(use-page-wrapper)/manage-pack/[token]/page.tsx`; add visible strings in `packages/i18n/locales/en/common.json`.
- [ ] T028 [US3] Add owner purchase listing with buyer/member details and related bookings, plus close and noted balance adjustment procedures in `packages/features/session-packs/services/SessionPackPurchaseAdminService.ts` and `packages/trpc/server/routers/viewer/sessionPacks/index.ts`.
- [ ] T029 [US3] Add the owner purchase-management view for status, expiry, used/available balance, bookings, close, and adjustment actions in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/session-packs/[packId]/purchases/page.tsx`; write each transition and before/after balance to the append-only activity service and add visible strings in `packages/i18n/locales/en/common.json`.

**Checkpoint**: Holders and members have separate capabilities, and owners can audit and administer each purchase.

---

## Phase 6: User Story 4 - Reschedule, cancel, and keep balances fair (Priority: P2)

**Goal**: Preserve the pack balance through reschedules, return a reserved session once on eligible cancellation or decline, and keep already-booked sessions valid after expiry.

**Independent Test**: Book with a pack, reschedule and confirm no extra session is spent, then cancel before start and confirm exactly one session is returned; verify host-requested reschedule also releases the session.

### Tests for User Story 4

- [ ] T030 [P] [US4] Add idempotency tests for cancellation, decline, client reschedule carry-over, host-requested reschedule return, and expiry after booking in `packages/features/bookings/lib/sessionPacksLifecycle.integration-test.ts`.

### Implementation for User Story 4

- [ ] T031 [US4] Return a reserved session atomically and at most once for pre-start cancellations and declines in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`.
- [ ] T032 [US4] Transfer the existing redemption to the replacement booking without changing balance for client reschedules, and return it for host-requested reschedules, in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`.
- [ ] T033 [US4] Preserve pre-expiry bookings when a purchase later expires and reject only new redemptions in `packages/features/session-packs/services/SessionPackBookingService.ts`.

**Checkpoint**: Cancellation and reschedule paths maintain the one-session-per-booking invariant without invalidating booked future sessions.

---

## Phase 7: User Story 5 - Receive balance reminders (Priority: P3)

**Goal**: Send one low-balance reminder when a purchase reaches one available session and one expiry reminder seven days before expiry when sessions remain.

**Independent Test**: Trigger both reminder conditions, retry dispatch, and verify the buyer receives one message per qualifying trigger with current balance and a Manage pack link.

### Tests for User Story 5

- [ ] T034 [P] [US5] Add reminder eligibility, persisted claim, retry, and duplicate-delivery tests in `packages/features/session-packs/services/SessionPackReminderService.test.ts`.

### Implementation for User Story 5

- [ ] T035 [US5] Implement persisted reminder claims keyed by purchase and qualifying activity/expiry trigger, retryable sending, and exact one-session/seven-day eligibility in `packages/features/session-packs/services/SessionPackReminderService.ts`.
- [ ] T036 [US5] Add authenticated cron dispatch for due low-balance and expiry reminders in `apps/web/app/api/cron/session-pack-reminders/route.ts` and send the buyer email through `packages/emails/src/templates/SessionPackReminderEmail.tsx`.

**Checkpoint**: Reminder retries do not send duplicates, and ineligible depleted or no-expiry purchases receive no expiry reminder.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close shared access, localization, and documented validation gaps across all stories.

- [ ] T037 [P] Review all Session Packs UI strings and complete missing English entries in `packages/i18n/locales/en/common.json`.
- [ ] T038 Verify every owner, public, checkout, holder, reminder, and booking path enforces the server-side feature flag and uses narrow response projections in `packages/features/session-packs/` and `packages/trpc/server/routers/`.
- [ ] T039 Run the focused service, booking lifecycle, type-check, and Biome commands documented in `specs/003-session-packs/quickstart.md` and resolve failures in the affected source files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes shared types and can start immediately.
- **Foundational (Phase 2)**: Depends on T001; T002-T005 block all user story implementation because every story uses the shared schema, gate, and transaction/audit primitives.
- **User Stories (Phase 3+)**: Depend on Phase 2. T006-T007 and other story test tasks precede the implementation they cover.
- **Polish (Phase 8)**: Depends on the stories selected for delivery; T039 runs after their implementations and tests are present.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story. It supplies purchase and checkout flows used by later stories.
- **US2 (P1)**: Starts after Phase 2; integrated acceptance depends on US1 purchase creation, while lookup and booking work can proceed against seeded purchases.
- **US3 (P2)**: Starts after Phase 2; purchase token issuance from US1 is required. Booking history and member booking integration use US2 redemption data.
- **US4 (P2)**: Depends on US2 reservation/redemption integration.
- **US5 (P3)**: Depends on Phase 2 activity/reminder persistence and US1 active purchase creation; qualifying balance transitions are produced by US2 and US4.

### Parallel Opportunities

- T002, T004, and T005 can be split across different files after T001; T003 depends on T002's schema design.
- Within US1, T006 and T007 are separate test files; T008/T009 service work can proceed alongside T011 provider-adapter work after schema types settle. T014 and T015 are separate UI surfaces after their procedures exist.
- Within US2, T016 and T017 are separate test files. Regular/recurring booking work (T020-T021) can proceed alongside picker work (T019); seated booking (T022) is isolated to the seat flow.
- Within US3, T024 can be written alongside the owner purchase-management work; holder page work (T027) is separate from owner page work (T029) once the corresponding procedures exist.
- Within US4, T031 cancellation paths and T032 reschedule paths touch separate lifecycle handlers and can proceed in parallel after T030 is written.
- Within US5, T034 can be written alongside reminder template preparation; cron route integration follows the reminder service.
- After Phase 2, US1 and initial US2 implementation can proceed in parallel with seeded data. US3, US4, and US5 follow their stated data dependencies for end-to-end completion.

## Parallel Example: User Story 1

```bash
# Write independent test coverage before implementation:
Task: "Add pack validation and owner lifecycle tests in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Add verified checkout and activation tests in packages/features/session-packs/services/SessionPackCheckoutService.test.ts"

# After shared schema types are available, parallelize service and provider work:
Task: "Implement pack persistence and eligible-event queries in packages/features/session-packs/repositories/SessionPackRepository.ts"
Task: "Define and implement the supported pack checkout adapter in packages/types/PaymentService.d.ts and packages/app-store/<provider>/lib/"
```

## Parallel Example: User Story 2

```bash
# Add independent tests before implementing the separate booking boundaries:
Task: "Test eligibility and concurrent reservations in packages/features/session-packs/services/SessionPackBookingService.test.ts"
Task: "Test recurring and seated reservations in packages/features/bookings/lib/sessionPacksBooking.integration-test.ts"

# After the booking service API is agreed, work on separate surfaces:
Task: "Build pack choice UI in packages/features/bookings/components/SessionPackPicker.tsx"
Task: "Integrate recurring occurrence reservations in packages/features/bookings/lib/service/RecurringBookingService.ts"
Task: "Integrate attendee-seat reservations in packages/features/bookings/lib/handleSeats/create/createNewSeat.ts"
```

## Parallel Example: User Story 3

```bash
# Separate holder and owner experiences after their procedures are defined:
Task: "Build private holder view in apps/web/app/(use-page-wrapper)/manage-pack/[token]/page.tsx"
Task: "Build owner purchase administration in apps/web/app/(use-page-wrapper)/settings/my-account/session-packs/[packId]/purchases/page.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete the US1 tests and implementation tasks.
3. Validate publish, public sale page, verified checkout/manual purchase, active balance, expiry, and buyer confirmation independently.
4. Deliver the initial pack-selling increment before adding booking redemption.

### Incremental Delivery

1. Complete shared persistence and feature gate.
2. Deliver US1 create/sell and confirm purchases become active only after verified payment.
3. Add US2 pack selection and atomic use in web and embed booking.
4. Add US3 holder and owner administration, then US4 cancellation/reschedule handling.
5. Add US5 reminders and complete cross-cutting validation.

### Parallel Team Strategy

1. Complete the schema, flag, and shared domain primitives together.
2. After the foundation, assign separate work to US1 owner/sales, US2 booking eligibility and integration, and US3 holder/owner views after US1 token issuance is defined.
3. Assign US4 lifecycle handlers after US2 redemption writes are stable, and US5 reminder delivery after activity events are stable.

## Notes

- `[P]` marks tasks that can proceed in parallel because they use separate files and have no dependency on incomplete work.
- `[US#]` maps each story task to its specification story; setup, foundation, and polish tasks have no story label.
- Data-model citations in T002 and T003 identify constrained fields by their canonical `Entity.field` names in `data-model.md`.
- The payment provider set and concrete provider adapter paths must be aligned with providers that implement verified pack checkout; providers without that capability are not selectable.
