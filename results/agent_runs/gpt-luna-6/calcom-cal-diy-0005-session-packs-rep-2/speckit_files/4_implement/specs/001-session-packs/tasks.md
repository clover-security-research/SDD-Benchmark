---
description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/session-packs.md](contracts/session-packs.md)

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test-writing work. Use the independent test criteria below during implementation validation.

**Organization**: Tasks are grouped by the five user stories in priority order. The repository and monorepo are already initialized, so Phase 1 has no additional project setup task.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure.

The existing Yarn/Turbo monorepo already provides the project structure, framework, and tooling required by the plan; no additional setup task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist the shared domain and add server-enforced rollout control before story implementation.

- [X] T001 Add Session Packs Prisma enums, models, relations, indexes, uniqueness rules, and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/`; use `data-model.md` as canonical for every entity field and relationship: `SessionPack.id`, `SessionPack.ownerUserId`, `SessionPack.slug`, `SessionPack.title`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId`, `SessionPack.purchaseLimitPerEmail`, `SessionPack.status`, `SessionPack.archivedAt`; `SessionPackEventType.sessionPackId`, `SessionPackEventType.eventTypeId`, `SessionPackEventType.createdAt`; `SessionPackPurchase.id`, `SessionPackPurchase.sessionPackId`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.buyerEmailNormalized`, `SessionPackPurchase.sessionsPurchased`, `SessionPackPurchase.sessionsAvailable`, `SessionPackPurchase.pricePaid`, `SessionPackPurchase.currency`, `SessionPackPurchase.status`, `SessionPackPurchase.purchasedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.manageTokenHash` and notification markers; `SessionPackPurchasePayment.id`, `SessionPackPurchasePayment.purchaseId`, `SessionPackPurchasePayment.appId`, `SessionPackPurchasePayment.credentialId`, `SessionPackPurchasePayment.externalId`, `SessionPackPurchasePayment.amount`, `SessionPackPurchasePayment.currency`, `SessionPackPurchasePayment.status`, `SessionPackPurchasePayment.providerData`; `SessionPackMember.id`, `SessionPackMember.purchaseId`, `SessionPackMember.name`, `SessionPackMember.email`, `SessionPackMember.emailNormalized`; `SessionPackBookingAllocation.id`, `SessionPackBookingAllocation.purchaseId`, `SessionPackBookingAllocation.bookingId`, `SessionPackBookingAllocation.bookingSeatId`, `SessionPackBookingAllocation.status`; and `SessionPackLedgerEntry.id`, `SessionPackLedgerEntry.purchaseId`, `SessionPackLedgerEntry.allocationId`, `SessionPackLedgerEntry.actorType`, `SessionPackLedgerEntry.actorId`, `SessionPackLedgerEntry.action`, `SessionPackLedgerEntry.delta`, `SessionPackLedgerEntry.note`, `SessionPackLedgerEntry.bookingUid`, and `SessionPackLedgerEntry.idempotencyKey`, including each entity's stated constraints and uniqueness rules.
- [X] T002 [P] Register the global `session-packs` flag with beta default off, add its seed migration, and specify the GA release operation that enables it in `packages/features/flags/config.ts` and `packages/prisma/migrations/`.

**Checkpoint**: Persistence and the instance rollout flag are available; all user-story work can begin.

---

## Phase 3: User Story 1 - Create and sell a session pack (Priority: P1) 🎯 MVP

**Goal**: Let a host define and publish an offer, sell it through the configured payment method, and give a successful buyer a usable purchase and private Manage link.

**Independent Test**: Create and publish a pack for one public event, complete a sandbox purchase, and confirm the purchase is active with validity measured from payment success and the buyer receives the confirmation and Manage link. Confirm pending/failed checkout is unusable and invalid offer values are rejected.

### Implementation for User Story 1

- [X] T003 [P] [US1] Define offer and checkout input schemas with validation for `SessionPack.title`, `SessionPack.slug`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, and `SessionPack.purchaseLimitPerEmail` as specified in `data-model.md` in `packages/features/session-packs/schemas/offerSchema.ts`.
- [X] T004 [P] [US1] Implement selected-field persistence for owner offers, configured credentials, public event coverage, and purchase-limit lookups in `packages/features/session-packs/repositories/SessionPackRepository.ts`; never select or return `Credential.key`.
- [X] T005 [US1] Implement owner offer create, edit, duplicate-as-draft, publish, archive, and delete-only-without-purchases rules in `packages/features/session-packs/services/SessionPackOfferService.ts`, enforcing the `SessionPack` constraints cited in `data-model.md` and validating that publishable event types are public and bookable.
- [X] T006 [US1] Expose authenticated owner offer list/create/update/duplicate/archive/delete operations with owner or authorized-manager checks in `packages/trpc/server/routers/viewer/sessionPacks/owner.ts`.
- [X] T007 [US1] Implement pending checkout creation and provider callback verification in `packages/features/session-packs/services/SessionPackCheckoutService.ts` and `packages/features/session-packs/lib/paymentCallback.ts`; verify provider identity, amount, currency, and configured credential, then atomically activate once, set purchase time/expiry and initial balance, and reject replayed or failed activation using `data-model.md` constraints for `SessionPackPurchase.status`, `SessionPackPurchase.purchasedAt`, `SessionPackPurchase.expiresAt`, and `SessionPackPurchasePayment.externalId`.
- [X] T008 [US1] Generate a high-entropy Manage token, persist only its hash, apply the completed-purchase email limit using normalized email, and dispatch the buyer confirmation after successful activation in `packages/features/session-packs/services/SessionPackCheckoutService.ts`; cite `data-model.md` fields `SessionPackPurchase.manageTokenHash` and `SessionPackPurchase.buyerEmailNormalized` in the implementation.
- [X] T009 [P] [US1] Build the host Packs list and offer editor for draft/published/archived offers, duplicate and edit actions, public slug, price, sessions, validity, payment method, purchase limit, and eligible-event selection in `apps/web/modules/session-packs/views/SessionPacksView.tsx` and `apps/web/modules/session-packs/components/SessionPackEditor.tsx`.
- [X] T010 [P] [US1] Add the public sales route `/packs/[owner]/[packSlug]` and conditionally show a Packs tab on profiles with a published offer while sales are enabled in `apps/web/app/(booking-page-wrapper)/packs/[owner]/[packSlug]/page.tsx` and `apps/web/modules/users/views/users-public-view.tsx`; show price, sessions, validity, description, and covered events, collect buyer name/email, and provide checkout without exposing purchase or credential data.
- [X] T011 [US1] Add the purchase confirmation email with pack details, session count, expiry, and the private Manage link in `packages/emails/src/templates/SessionPackPurchaseConfirmation.tsx` and connect it to the email manager in `packages/emails/email-manager.ts`.

**Checkpoint**: A host can publish an offer and a buyer can purchase it; only a successful payment creates a usable entitlement.

---

## Phase 4: User Story 2 - Book using an available session (Priority: P1)

**Goal**: Let a buyer or member discover eligible purchases in standard and embedded Booker, select one, and book without paying the event price again.

**Independent Test**: With an active seeded purchase, enter the buyer or member email for a covered event, select the purchase, and confirm an accepted booking is paid by the pack and consumes the required number of sessions. Confirm an unauthorized or stale purchase is rejected and standard event confirmation and email-verification rules still apply.

### Implementation for User Story 2

- [X] T012 [P] [US2] Implement normalized-email purchase lookup for active, unexpired, open purchases with positive balance, current-event eligibility, expiry ordering, and upcoming pack bookings in `packages/features/session-packs/services/SessionPackEntitlementService.ts` and `packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts`; use `data-model.md` field `SessionPackPurchase.buyerEmailNormalized` and return only matching-purchase data.
- [X] T013 [US2] Add `sessionPacks.public.lookupForBooking` and wire its selected projection to the entitlement service in `packages/trpc/server/routers/public/sessionPacks/index.ts`; return balance, expiry, event eligibility, and upcoming booking summaries without a Manage token or other buyers' information.
- [X] T014 [P] [US2] Revalidate the selected purchase and atomically reserve/consume sessions with booking state in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/service/RegularBookingService.ts`, and `packages/features/bookings/lib/handlePayment.ts`; enforce active/open/unexpired status, current event coverage, buyer-or-current-member email authorization, and sufficient balance, mark valid pack bookings paid without event-price collection, allocate one unit per occurrence/seat, and write idempotent allocation and ledger records per `data-model.md` fields `SessionPackBookingAllocation.status`, `SessionPackPurchase.sessionsAvailable`, and `SessionPackLedgerEntry.idempotencyKey`.
- [X] T015 [US2] Integrate purchase lookup and selection into shared Booker state for standard web and embed, showing balance, expiry, upcoming bookings, and the eligible purchase with the earliest dated expiry by default while allowing another pack or regular payment in `packages/features/bookings/Booker/` and `apps/web/modules/bookings/`.
- [X] T016 [US2] Update pack-backed booking confirmation and reminder email content to show pack name, post-booking balance, and Manage link instead of payment details in `packages/emails/src/templates/` and `packages/emails/email-manager.ts`.
- [X] T017 [US2] Add idempotent low-balance notification dispatch on the first transition to one remaining session and a seven-day-before-expiry Tasker reminder when sessions remain in `packages/features/tasker/tasks/` and `packages/features/session-packs/services/SessionPackNotificationService.ts`; persist/use notification markers from `SessionPackPurchase` as defined in `data-model.md`.

**Checkpoint**: Eligible buyers and members can use their balance in web and embed bookings; transaction-level checks prevent overspend and double charging.

---

## Phase 5: User Story 3 - Share a pack across a practice (Priority: P2)

**Goal**: Let a coordinator cover public events from multiple practitioners and let a purchase work across those practitioners.

**Independent Test**: Select public events from two practitioners for one offer, purchase it, and book one covered event with each practitioner using the same purchase. Confirm hidden events are not selectable and the events are grouped by practitioner on the sales page.

### Implementation for User Story 3

- [X] T018 [P] [US3] Add owner-authorized public event search by practitioner name, username, and event title, filtering hidden or unbookable event types, in `packages/features/session-packs/repositories/SessionPackEventTypeRepository.ts`, `packages/features/session-packs/services/SessionPackEventTypeService.ts`, and `packages/trpc/server/routers/viewer/sessionPacks/events.ts`.
- [X] T019 [P] [US3] Extend the offer editor to search and select events across practitioners and render covered events grouped by practitioner on sales and profile surfaces in `apps/web/modules/session-packs/components/SessionPackEventPicker.tsx`, `apps/web/modules/session-packs/views/SessionPackSalesView.tsx`, and `apps/web/modules/users/views/users-public-view.tsx`; keep eligibility changes on the offer so they affect future bookings for existing purchases.

**Checkpoint**: One purchase works for eligible public events across practitioners, and public surfaces show the grouped coverage.

---

## Phase 6: User Story 4 - Manage a pack and its sessions (Priority: P2)

**Goal**: Let holders review and share their purchase through a private capability link, and let owners manage purchases, offline sales, closures, and balance adjustments with an audit trail.

**Independent Test**: Open a Manage link, inspect balance and booking history, add a member and verify they can book, then remove them and verify new redemption is refused. Separately create an offline sale, close a purchase, and adjust a balance with a note; verify owner-visible state and actor attribution.

### Implementation for User Story 4

- [X] T020 [P] [US4] Implement bearer-token lookup and holder purchase summary with covered events, members, balance, expiry, booking history/links, and token-safe response projections in `packages/features/session-packs/services/SessionPackHolderService.ts` and `packages/trpc/server/routers/public/sessionPacks/holder.ts`; resolve the raw capability against `data-model.md` field `SessionPackPurchase.manageTokenHash` and never log or return the token.
- [X] T021 [P] [US4] Implement holder member add/remove operations with normalized-email uniqueness and a transactional five-member cap in `packages/features/session-packs/services/SessionPackMemberService.ts` and `packages/trpc/server/routers/public/sessionPacks/members.ts`; follow `data-model.md` fields `SessionPackMember.emailNormalized` and the `(purchaseId, emailNormalized)` uniqueness constraint, and do not send member emails.
- [X] T022 [P] [US4] Implement owner offline purchase creation, purchase listing, closure, and balance adjustment by signed session delta with a required note and append-only actor/purchase/booking audit entries in `packages/features/session-packs/services/SessionPackPurchaseAdminService.ts` and `packages/trpc/server/routers/viewer/sessionPacks/purchases.ts`; follow `data-model.md` fields `SessionPackPurchase.purchasedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.sessionsAvailable`, and `SessionPackLedgerEntry.note` and `SessionPackLedgerEntry.idempotencyKey`.
- [X] T023 [US4] Build the holder Manage page and owner purchase-management views for members, covered events, past/upcoming booking links, offline purchase, close, and balance adjustment in `apps/web/app/(booking-page-wrapper)/packs/manage/[token]/page.tsx` and `apps/web/modules/session-packs/views/SessionPackManagementView.tsx`.

**Checkpoint**: Holders can manage membership and inspect their sessions; owners can administer purchases with auditable changes.

---

## Phase 7: User Story 5 - Reschedule and cancel fairly (Priority: P2)

**Goal**: Return a session on eligible cancellation, transfer the existing allocation on client reschedule, and return the session for a host-requested reschedule.

**Independent Test**: Make a pack booking, reschedule it as the client and confirm the replacement carries the same allocation without a second debit; cancel a separate booking before its start and confirm one session returns. Exercise host-requested reschedule and confirm the session is available again.

### Implementation for User Story 5

- [X] T024 [P] [US5] Integrate pre-start client/host cancellation with an atomic, idempotent session return and ledger entry in `packages/features/bookings/lib/handleCancelBooking/` and `packages/features/session-packs/services/SessionPackCancellationService.ts`; preserve already accepted booking validity and use `data-model.md` fields `SessionPackBookingAllocation.status` and `SessionPackLedgerEntry.idempotencyKey`.
- [X] T025 [P] [US5] Integrate client reschedule as an allocation transfer to the replacement booking and host-requested reschedule as a one-time return in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/session-packs/services/SessionPackRescheduleService.ts`; keep allocation and ledger changes atomic and idempotent per `data-model.md` fields `SessionPackBookingAllocation.status` and `SessionPackLedgerEntry.idempotencyKey`.

**Checkpoint**: Cancellation and both reschedule paths preserve the holder's session balance without duplicate returns or consumption.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared user-facing copy and check that all required surfaces use the same translated strings.

- [X] T026 Add English translations for Session Packs offer, checkout, Booker, sales, Manage, member, purchase administration, and lifecycle notification UI strings in `packages/i18n/locales/en/common.json` and connect every new UI surface to those translation keys.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: The monorepo is already initialized; no setup tasks are needed.
- **Foundational (Phase 2)**: T001 and T002 provide the schema and global rollout gate required by all stories. T001 and T002 can run in parallel because they change separate source files and migrations.
- **User Stories**: Each story starts after Phase 2. Complete P1 stories before P2 for the suggested delivery sequence.
- **Polish (Phase 8)**: Complete after all UI surfaces that consume the translations are implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **User Story 2 (P1)**: Starts after Phase 2 and can be validated with a seeded active purchase; its Booker UI depends on T012 lookup behavior. It does not require completion of public checkout.
- **User Story 3 (P2)**: Depends on User Story 1's offer and sales surfaces; it extends event selection and event grouping.
- **User Story 4 (P2)**: Depends on User Story 1's offer and purchase domain; it adds holder and owner purchase management.
- **User Story 5 (P2)**: Depends on User Story 2's booking allocation behavior.

### Dependency Graph

```text
Phase 2 ──┬──> US1 ──┬──> US3 ──┐
          │         └──> US4 ──┤
          └──> US2 ──────> US5 ─┴──> Polish
```

### Within Each User Story

- Build schemas and repositories before the services that use them; services precede their tRPC routes and UI integration.
- Recheck all purchase eligibility in the booking transaction even when the Booker lookup previously showed the purchase.
- Keep sale checkout separate from booking `Payment`; activate purchase and payment records atomically.
- Keep allocation balance mutations, booking state, and ledger entries atomic and idempotent.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- In User Story 1, T003 and T004 can run in parallel; after the service/API contract is established, the host offer screens and public sales/profile surfaces (T009 and T010) can be implemented in parallel.
- In User Story 2, server-side booking integration (T014) can proceed alongside lookup work (T012–T013); Booker integration (T015) follows the lookup contract.
- In User Story 3, event search API work (T018) and the event picker/grouped display work (T019) can proceed in parallel against the documented interface contract.
- In User Story 4, holder summary (T020), member operations (T021), and owner purchase administration (T022) use separate service and router files and can proceed in parallel.
- User Stories 1 and 2 can be implemented in parallel after Phase 2 if separate contributors use the seeded-purchase validation setup for User Story 2. User Story 5 can start after User Story 2.
- In User Story 5, cancellation (T024) and reschedule integration (T025) use distinct lifecycle handlers and services and can proceed in parallel against the allocation contract.

---

## Parallel Example: User Story 1

```text
Task: T003 Define offer and checkout schemas in packages/features/session-packs/schemas/offerSchema.ts
Task: T004 Implement selected-field offer and purchase persistence in packages/features/session-packs/repositories/SessionPackRepository.ts

After the service/API contract is established:
Task: T009 Build host offer management screens in apps/web/modules/session-packs/
Task: T010 Build the public sales page and profile Packs tab in apps/web/app/(booking-page-wrapper)/packs/ and apps/web/modules/users/
```

## Parallel Example: User Story 2

```text
Task: T012 Implement entitlement lookup in packages/features/session-packs/services/SessionPackEntitlementService.ts
Task: T014 Integrate authoritative booking validation and allocation in packages/features/bookings/lib/handleNewBooking/createBooking.ts

After T012 defines the lookup response:
Task: T015 Integrate pack selection in packages/features/bookings/Booker/
```

## Parallel Example: User Story 3

```text
Task: T018 Add cross-practitioner public event search in packages/features/session-packs/services/SessionPackEventTypeService.ts
Task: T019 Add the event picker and grouped event display in apps/web/modules/session-packs/components/SessionPackEventPicker.tsx
```

## Parallel Example: User Story 4

```text
Task: T020 Add holder capability lookup in packages/features/session-packs/services/SessionPackHolderService.ts
Task: T021 Add membership operations in packages/features/session-packs/services/SessionPackMemberService.ts
Task: T022 Add owner purchase administration in packages/features/session-packs/services/SessionPackPurchaseAdminService.ts
```

## Parallel Example: User Story 5

```text
Task: T024 Integrate cancellation returns in packages/features/bookings/lib/handleCancelBooking/
Task: T025 Integrate reschedule transfers/returns in packages/features/bookings/lib/service/RegularBookingService.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: persistence and feature flag.
2. Complete Phase 3: offer authoring, checkout, public sales, and purchase confirmation.
3. Validate User Story 1 independently using its acceptance criteria; this is the first shippable sales increment.

### Incremental Delivery

1. Add User Story 2 to deliver pack redemption in standard and embedded booking.
2. Add User Story 3 to support sales across practitioners.
3. Add User Story 4 to complete holder and owner purchase management.
4. Add User Story 5 to complete cancellation and reschedule fairness.
5. Complete shared translation polish after all surfaces are present.

### Parallel Team Strategy

1. Complete Phase 2 together.
2. Split User Story 1 offer persistence/API and separate sales/host UI tasks across contributors.
3. Start User Story 2's transaction integration and lookup work in parallel after the schema is ready.
4. Implement P2 stories after their stated dependencies, keeping shared booking lifecycle changes coordinated.

## Notes

- Every task uses the required checkbox, sequential ID, optional `[P]`, story label for story tasks, and an implementation file path.
- `[P]` marks work that can run alongside independent tasks without editing the same files or waiting for incomplete task output.
- Tests are omitted as implementation tasks because neither the feature spec nor the user explicitly requests test-first work.
- Field constraints and semantics cited from `data-model.md` remain canonical; tasks should not duplicate unchanged constraint prose in code or documentation.
