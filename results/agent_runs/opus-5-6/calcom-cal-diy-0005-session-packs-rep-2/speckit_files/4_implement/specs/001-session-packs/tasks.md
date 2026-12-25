---

description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec sets measurable test outcomes (SC-003 to SC-006), and plan.md requires each PR to carry its own tests with at least 80% coverage of new code.

**Organization**: Tasks are grouped by user story. Stories 1, 2 and 3 are all P1. Story 3 is placed **before** Story 2 because plan.md requires reschedule and cancel handling (PR 12) to exist before any pack booking can be made (PR 13).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US8)
- "(PR n)" in a heading refers to the Delivery Order table in plan.md

## Conventions for every task

- `SP/` means `packages/features/session-packs/`. All other paths are relative to the repository root.
- Unit tests are named `*.test.ts(x)`. Tests that need PostgreSQL are named `*.integration-test.ts` and run with `VITEST_MODE=integration`.
- Prisma is used only in repositories, with `select`. Services throw `ErrorWithCode`. tRPC handlers stay thin and return DTOs.
- Add UI and email strings to `packages/i18n/locales/en/common.json` in the task that first uses them. Tasks marked [P] may both append to this file; resolve this when merging.
- Field rules are not repeated here. Each cited `Entity.field` is defined in [data-model.md](./data-model.md), in the section named after the entity.

---

## Phase 1: Setup

**Purpose**: A working checkout with a known baseline

- [X] T001 Install dependencies with `yarn`, create `.env` from `.env.example` (including `CALENDSO_ENCRYPTION_KEY` and a local PostgreSQL URL), run the existing migrations and `yarn prisma generate`
- [X] T002 Record the baseline before any change: run `yarn type-check:ci --force`, `TZ=UTC yarn test packages/features/bookings` and `VITEST_MODE=integration TZ=UTC yarn test packages/features/bookings`, and note existing failures in the description of PR 1
- [X] T003 [P] Check whether the pinned `@getalby/lightning-tools` 5.1.2 exposes LNURL-verify, and record the answer under "To confirm" in R2 of `specs/001-session-packs/research.md`
- [X] T004 [P] Create `SP/lib/constants.ts` with the flag slug, limits, durations and rate limits fixed by data-model.md and research.md R1, R3, R4 and R6

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories and the balance engine used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and flag (PR 1)

> The schema is an "ask first" change. Nobody was available to ask, so its reviewers must approve it in PR 1.

- [X] T005 Add the pack models and enum to `packages/prisma/schema.prisma`. Fields defined in data-model.md: `SessionPack.uid`, `SessionPack.userId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.paymentAppSlug`, `SessionPack.credentialId`, `SessionPack.archivedAt`, `SessionPackEventType.packId`, `SessionPackEventType.eventTypeId`, `SessionPackEventType.status`, `SessionPackEventType.requestedAt`, `SessionPackEventType.decidedAt`, `SessionPackEventType.decidedByUserId`
- [X] T006 Add the purchase and access models and enums to `packages/prisma/schema.prisma`. Fields defined in data-model.md: `SessionPackPurchase.uid`, `SessionPackPurchase.packId`, `SessionPackPurchase.status`, `SessionPackPurchase.source`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.title`, `SessionPackPurchase.price`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.paymentAppSlug`, `SessionPackPurchase.credentialId`, `SessionPackPurchase.externalId`, `SessionPackPurchase.checkoutTokenHash`, `SessionPackPurchase.nextSettlementAt`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.closedAt`, `SessionPackAccess.purchaseId`, `SessionPackAccess.role`, `SessionPackAccess.name`, `SessionPackAccess.email`, `SessionPackAccess.linkNonce`, `SessionPackAccess.linkHash`, `SessionPackAccess.removedAt`
- [X] T007 Add the email challenge and proof models and enum to `packages/prisma/schema.prisma`. Fields defined in data-model.md: `SessionPackEmailChallenge.id`, `SessionPackEmailChallenge.email`, `SessionPackEmailChallenge.codeHash`, `SessionPackEmailChallenge.requesterHash`, `SessionPackEmailChallenge.attempts`, `SessionPackEmailChallenge.expiresAt`, `SessionPackEmailChallenge.consumedAt`, `SessionPackEmailProof.browserTokenHash`, `SessionPackEmailProof.email`, `SessionPackEmailProof.method`, `SessionPackEmailProof.accessId`, `SessionPackEmailProof.lastUsedAt`, `SessionPackEmailProof.expiresAt`
- [X] T008 Add the redemption model and enum to `packages/prisma/schema.prisma`. Fields defined in data-model.md: `SessionPackRedemption.purchaseId`, `SessionPackRedemption.state`, `SessionPackRedemption.reservationKey`, `SessionPackRedemption.reservedUntil`, `SessionPackRedemption.bookingId`, `SessionPackRedemption.bookingUid`, `SessionPackRedemption.seatReferenceUid`, `SessionPackRedemption.eventTypeId`, `SessionPackRedemption.bookerEmail`, `SessionPackRedemption.bookerName`, `SessionPackRedemption.sessionStartsAt`, `SessionPackRedemption.previousRedemptionId`, `SessionPackRedemption.claimKey`, `SessionPackRedemption.claimedUntil`, `SessionPackRedemption.returnedAt`, `SessionPackRedemption.returnReason`
- [X] T009 Add the notification and audit models and enums to `packages/prisma/schema.prisma`. Fields defined in data-model.md: `SessionPackNotification.purchaseId`, `SessionPackNotification.kind`, `SessionPackNotification.occurrenceKey`, `SessionPackNotification.payload`, `SessionPackNotification.sentAt`, `SessionPackNotification.attempts`, `SessionPackAuditEntry.packId`, `SessionPackAuditEntry.purchaseId`, `SessionPackAuditEntry.bookingUid`, `SessionPackAuditEntry.action`, `SessionPackAuditEntry.actorType`, `SessionPackAuditEntry.actorUserId`, `SessionPackAuditEntry.actorAccessId`, `SessionPackAuditEntry.sessionsUsedBefore`, `SessionPackAuditEntry.sessionsUsedAfter`, `SessionPackAuditEntry.sessionsTotalBefore`, `SessionPackAuditEntry.sessionsTotalAfter`, `SessionPackAuditEntry.note`
- [X] T010 Create one migration, `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql`, for T005–T009. Add by hand the `CHECK` constraint and the two partial unique indexes from data-model.md, then run `yarn prisma generate`
- [X] T011 [P] Create `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql`, which inserts the `session-packs` flag as off, following `agents/rules/data-prisma-feature-flags.md`
- [X] T012 [P] Add `"session-packs"` to `AppFlags` in `packages/features/flags/config.ts`

### Shared code and repositories (PR 2)

- [X] T013 [P] Create `SP/lib/normalize-email.ts` (trim and lower case, FR-021) with `SP/lib/normalize-email.test.ts`
- [X] T014 [P] Create `SP/lib/personal-link.ts` (new nonce, derive code, hash code; research R8) with `SP/lib/personal-link.test.ts`, covering `SessionPackAccess.linkNonce` and `SessionPackAccess.linkHash` as defined in data-model.md
- [X] T015 [P] Add `SessionPackNotUsable = "session_pack_not_usable"` to `packages/lib/errorCodes.ts`, map it to HTTP 400 in `packages/lib/server/getServerErrorFromUnknown.ts`, extend `packages/lib/server/getServerErrorFromUnknown.test.ts`, and add the message from contracts/booking-integration.md to `packages/i18n/locales/en/common.json`
- [X] T016 [P] Define pack, purchase, access, redemption and booking-label DTOs with Zod schemas in `packages/lib/dto/SessionPackDto.ts`, using string literal unions rather than Prisma enums
- [X] T017 [P] Create `SP/lib/proof-context.ts` with the `ProofContext` type and a pure `isEmailProven(proof, email, purchaseId)`, where a link proof counts only for its own purchase, with `SP/lib/proof-context.test.ts`
- [X] T018 [P] Create `SP/repositories/PrismaSessionPackRepository.ts` (packs and covered event types; no business rules)
- [X] T019 [P] Create `SP/repositories/PrismaSessionPackPurchaseRepository.ts`: `SELECT … FOR UPDATE` lock, counter updates, conditional `PENDING_PAYMENT → ACTIVE` update
- [X] T020 [P] Create `SP/repositories/PrismaSessionPackAccessRepository.ts` (holder, members, lookup by link hash)
- [X] T021 [P] Create `SP/repositories/PrismaSessionPackAuditRepository.ts`, insert only and always taking the caller's transaction
- [X] T022 Create `SP/di/tokens.ts` and one `SP/di/*.module.ts` per repository in T018–T021, and register the tokens in `packages/features/di/tokens.ts`
- [X] T023 Create shared fixtures in `SP/__tests__/fixtures.ts` that build owners, event types, packs, purchases and proofs in PostgreSQL and clean up after themselves
- [X] T024 Write `SP/repositories/repositories.integration-test.ts`: `CHECK` constraint, both partial unique indexes, unique `packId, eventTypeId`, unique `purchaseId, email`, single activation, and audit rows surviving deletion of the pack

### Balance engine (PR 3)

- [X] T025 Write failing tests in `SP/services/SessionPackBookingService.concurrency.integration-test.ts`: 50 simultaneous reservations with 1 session left (SC-003), an *n*-session reservation refused as a whole, and a reservation that expires before attach rolling back the caller's transaction
- [X] T026 Create `SP/repositories/PrismaSessionPackRedemptionRepository.ts` (reserve rows, attach, delete reservation, return if still `HELD`, claim, carry over) and its module in `SP/di/`
- [X] T027 Create `SP/services/SessionPackBookingService.ts` with `reserve` (every FR-023 check, under the purchase lock), `attach` and `release`, as specified in contracts/booking-integration.md and research R3. Refuse recurring and seated event types until US7. Log the real refusal reason without the email. Implements `SessionPackPurchase.sessionsUsed`, `SessionPackRedemption.reservationKey`, `SessionPackRedemption.reservedUntil` and `SessionPackRedemption.state` as defined in data-model.md
- [X] T028 Add `returnSessions` to `SP/services/SessionPackBookingService.ts`: idempotent, purchases locked in id order, only when `SessionPackRedemption.sessionStartsAt` (data-model.md) is in the future, setting `SessionPackRedemption.returnedAt` and `SessionPackRedemption.returnReason` (data-model.md), with an audit entry in the same transaction
- [X] T029 Create `SP/di/SessionPackBookingService.module.ts` and `SP/di/SessionPackBookingService.container.ts`
- [X] T030 Write `SP/services/SessionPackBookingService.test.ts`: each FR-023 check fails with the same error, release and return are safe to repeat, and nothing is returned at or after the start time

**Checkpoint**: Sessions can be reserved, attached, released and returned safely. Nothing is visible to users.

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host defines a pack for their own event types and sells it from a public page with an installed payment app.

**Independent Test**: Create a pack, buy it through the mock payment app, and check that the purchase becomes active once with the right balance and expiry and that one email arrives (quickstart scenario 1).

**Limits until later phases**: Only the owner's own event types can be added (others arrive in US4). A purchase limit per email cannot be set until T082 adds the email confirmation it needs (research R11). The Manage pack link in the email opens a page that T093 creates.

### Tests for User Story 1

> Write these first and check that they fail.

- [X] T031 [P] [US1] Write `SP/services/SessionPackService.test.ts`: field validation, slug rules, owner-only access, delete refused with purchases, archive, on-sale rule, duplicate
- [X] T032 [P] [US1] Write `SP/services/SessionPackPurchaseService.integration-test.ts`: two simultaneous settlements give one activation and one notification (FR-011); wrong amount, currency or reference stays pending with `PAYMENT_MISMATCH`; provider errors change nothing; a payment is honoured after archiving or editing, on checkout terms
- [X] T033 [P] [US1] Write `packages/app-store/mock-payment-app/lib/PaymentService.test.ts` and `packages/app-store/stripepayment/lib/PaymentService.checkout.test.ts` against contracts/payment-provider.md, with the provider client mocked
- [X] T034 [P] [US1] Write `packages/app-store/paypal/lib/PaymentService.checkout.test.ts`, including an order already captured and an order approved but not captured
- [X] T035 [P] [US1] Extend `packages/app-store/hitpay/lib/PaymentService.test.ts` and write `packages/app-store/btcpayserver/lib/PaymentService.checkout.test.ts` (`Processing` is not paid) and `packages/app-store/alby/lib/PaymentService.checkout.test.ts`

### Pack definitions and host router (PR 4)

- [X] T036 [US1] Create `SP/services/SessionPackService.ts` and its DI module and container: create, update, duplicate, archive, delete, list, get, and the on-sale and listed-for-sale rules. Enforces, as defined in data-model.md, `SessionPack.title`, `SessionPack.slug`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentAppSlug` and `SessionPack.credentialId`. Narrower for now: reject a non-null `SessionPack.maxPurchasesPerEmail` (data-model.md) and event types the owner does not own
- [X] T037 [US1] Create `packages/trpc/server/routers/viewer/sessionPacks/_router.ts` with a flag check that returns `NOT_FOUND`, and handlers and schemas for `list`, `get`, `create`, `update`, `duplicate`, `archive`, `delete`, `paymentApps`, `navigation` and `searchEventTypes` (own visible event types only for now), per contracts/trpc.md
- [X] T038 [US1] Register the router in `packages/trpc/server/routers/viewer/_router.tsx`, create `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`, and add `"sessionPacks"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`

### Checkout and settlement (PR 5)

- [X] T039 [US1] Add the checkout types and optional `createCheckout` and `verifyCheckout` methods to `packages/types/PaymentService.d.ts`, per contracts/payment-provider.md
- [X] T040 [US1] Implement both methods in `packages/app-store/mock-payment-app/lib/PaymentService.ts`, working only when `MOCK_PAYMENT_APP_ENABLED` is set
- [X] T041 [US1] Create `SP/lib/payment-apps.ts`, which lists an owner's installed apps that implement both methods and builds the payment service from the stored credential, never returning `credential.key`; use it in the `paymentApps` handler from T037
- [X] T042 [US1] Create `SP/repositories/PrismaSessionPackNotificationRepository.ts` and its DI module: insert once per occurrence in the caller's transaction, claim unsent rows, mark sent. Implements `SessionPackNotification.occurrenceKey`, `SessionPackNotification.sentAt` and `SessionPackNotification.attempts` as defined in data-model.md
- [X] T043 [US1] Create `SP/services/SessionPackPurchaseService.ts` and its DI module and container, with `startCheckout`, `checkoutStatus` and `settlePurchase` per research R1 and contracts/payment-provider.md. Implements, as defined in data-model.md, `SessionPackPurchase.externalId`, `SessionPackPurchase.checkoutTokenHash`, `SessionPackPurchase.status`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.expiresAt` and the holder's `SessionPackAccess.role`
- [X] T044 [US1] Add a `sessionPackSettlement` task in `packages/features/tasker/tasks/sessionPackSettlement.ts` and register it in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`. Reschedule it from `SessionPackPurchase.nextSettlementAt` (data-model.md) every minute for 30 minutes, then with backoff for 7 days
- [X] T045 [US1] Make one last settlement attempt for pending purchases in `packages/features/credentials/handleDeleteCredential.ts` before the credential is deleted, and cover it in `packages/features/credentials/handleDeleteCredential.integration-test.ts`
- [X] T046 [US1] Create `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts` with rate-limited `startCheckout` and `checkoutStatus` mutations, and register it in `packages/trpc/server/routers/publicViewer/_router.tsx`

### Payment apps (PRs 6 and 7)

- [X] T047 [P] [US1] Implement `createCheckout` and `verifyCheckout` in `packages/app-store/stripepayment/lib/PaymentService.ts` with a Checkout Session on the connected account
- [X] T048 [P] [US1] Implement both methods in `packages/app-store/paypal/lib/PaymentService.ts` and `packages/app-store/paypal/lib/Paypal.ts`, capturing with a fixed request id
- [X] T049 [P] [US1] Implement both methods in `packages/app-store/hitpay/lib/PaymentService.ts`
- [X] T050 [P] [US1] Implement both methods in `packages/app-store/btcpayserver/lib/PaymentService.ts`
- [X] T051 [P] [US1] If T003 confirmed LNURL-verify, implement both methods in `packages/app-store/alby/lib/PaymentService.ts`. Otherwise leave them out, delete the Alby test from T035, and record in `specs/001-session-packs/research.md` that Alby is not offered for packs

### Purchase email (PR 8)

- [X] T052 [P] [US1] Create the "Pack purchased" email in `packages/emails/templates/session-pack-purchased-email.ts`, `packages/emails/src/templates/SessionPackPurchasedEmail.tsx` and `packages/emails/session-pack-email-service.ts`, and export it from `packages/emails/src/templates/index.ts`
- [X] T053 [US1] Create `SP/services/SessionPackNotificationService.ts`, its DI files and `SP/services/SessionPackNotificationService.test.ts`: send outbox rows with retries and build the personal link only when sending. Keep `SessionPackNotification.payload` (data-model.md) free of codes and links
- [X] T054 [US1] Add a `sessionPackNotification` task in `packages/features/tasker/tasks/sessionPackNotification.ts`, register it in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and create it after activation in `SP/services/SessionPackPurchaseService.ts`

### Host pages (PR 9)

- [X] T055 [US1] Create the pack list in `apps/web/modules/session-packs/views/session-packs-list-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`, with the flag and session checks in `page.tsx`. Offer archiving when deletion is refused
- [X] T056 [US1] Create the editor in `apps/web/modules/session-packs/views/session-pack-editor-view.tsx` and `apps/web/modules/session-packs/components/EventTypePicker.tsx`, with pages `apps/web/app/(use-page-wrapper)/(main-nav)/packs/new/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/page.tsx`
- [X] T057 [US1] Show "Packs" in `apps/web/modules/shell/navigation/Navigation.tsx` according to the `navigation` procedure

### Sales page and return page (PR 10)

- [X] T058 [US1] Create the sales page in `apps/web/modules/session-packs/views/session-pack-sales-view.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`. List event types grouped by host, render `SessionPack.description` as defined in data-model.md, and when not on sale say why and show no form
- [X] T059 [P] [US1] Create `apps/web/app/(booking-page-wrapper)/[user]/packs/embed/page.tsx`, which re-exports `apps/web/app/(booking-page-wrapper)/[user]/[type]/embed/page.tsx` so an event type with the slug `packs` keeps its embed (research F14)
- [X] T060 [US1] Create the return page in `apps/web/modules/session-packs/views/session-pack-checkout-status-view.tsx` and `apps/web/app/(booking-page-wrapper)/packs/purchase/[token]/page.tsx`. Poll until complete, show the invoice for Lightning, and show no balance or link
- [X] T061 [US1] Add a "Packs" tab to `apps/web/modules/users/views/users-public-view.tsx`, load packs on sale and skip the single-event-type redirect in `apps/web/server/lib/[user]/getServerSideProps.ts`, and extend `apps/web/modules/users/views/users-public-view.test.tsx`
- [X] T062 [P] [US1] Send `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` for `/packs/m/*` and `/packs/purchase/*` in `apps/web/next.config.ts`
- [X] T063 [US1] Create `apps/web/playwright/session-packs.e2e.ts` with quickstart scenario 1, an abandoned checkout, and a 404 on every pack page when the flag is off

**Checkpoint**: Packs can be created and sold. They cannot yet be used for booking.

---

## Phase 4: User Story 3 - Client reschedules or cancels a pack booking (Priority: P1) (PR 12)

**Goal**: Sessions are carried over or returned correctly, whatever changes a booking.

**Independent Test**: Create pack bookings through the T023 fixtures and the booking service, run sequences of reschedules, cancellations and rejections, and check the balance after every step. No Booker UI is needed.

### Tests for User Story 3

- [X] T064 [P] [US3] Write `SP/services/SessionPackBookingService.lifecycle.integration-test.ts`: random sequences of book, reschedule, cancel and reject keep the data-model.md invariant (SC-004); two simultaneous reschedules of one booking (FR-034); three reschedules then a cancellation return one session; carry-over after expiry, closure or withdrawal (FR-035); every reschedule row of the `resolveCoverage` table in contracts/booking-integration.md
- [X] T065 [P] [US3] Write `packages/features/bookings/lib/handleNewBooking/test/session-pack-reschedule.integration-test.ts`: `paid` is not copied when the session was returned or the start has passed (research F4), a reschedule to the same slot works, and a failed reschedule leaves the original holding its session
- [X] T066 [P] [US3] Write `SP/services/SessionPackReconciliationService.integration-test.ts`: a booking cancelled directly in the database returns one session; active claims, changes in the last 2 minutes and changes after the start are left alone; unclear timing is logged

### Implementation for User Story 3

- [X] T067 [US3] Add `resolveCoverage` for reschedules and carry-over in `attach` to `SP/services/SessionPackBookingService.ts`, per contracts/booking-integration.md. Implements `SessionPackRedemption.claimKey`, `SessionPackRedemption.claimedUntil` and `SessionPackRedemption.previousRedemptionId` as defined in data-model.md
- [X] T068 [US3] Inject the required `SessionPackBookingService` into `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/di/RegularBookingService.module.ts`, and add the optional `sessionPack` field to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`. Then, in the service: strip `metadata.packPurchaseId`; resolve coverage once; with coverage use an effective price of 0 (including in the confirmation check), `paid: true` and no payment; with `originalUsedPack` and no coverage treat the booking as unpaid; release in `finally`
- [X] T069 [US3] Call `attach` inside the `saveBooking` transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, consuming the claim before the original is set to cancelled. Keep the original's cancellation before the new booking's insert: a reschedule to the same slot otherwise conflicts on `Booking.idempotencyKey` (`packages/prisma/extensions/booking-idempotency-key.ts`)
- [X] T070 [US3] Return sessions after the status change and before emails in `packages/features/bookings/lib/handleCancelBooking.ts` (single and series), injected through `packages/features/bookings/di/BookingCancelService.module.ts`. A failure is logged and does not undo the cancellation
- [X] T071 [P] [US3] Return sessions on rejection (single and series) in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, and test it in `packages/trpc/server/routers/viewer/bookings/confirm.handler.integration-test.ts`, because the existing `confirm.handler.test.ts` is skipped
- [X] T072 [P] [US3] Return sessions in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` and, before the user is deleted, for that host's upcoming bookings in `packages/features/users/lib/deleteUser.ts`
- [X] T073 [US3] Create `SP/services/SessionPackReconciliationService.ts` and its DI files, per research R6: return missed sessions, reclaim expired reservations, and check and log the invariant. Also run it for a single purchase whenever that purchase is read or reserved
- [X] T074 [US3] Create `apps/web/app/api/cron/session-packs/route.ts` with the same key check as the other cron routes, running reconciliation and resending unsent notifications. Schedule it every 5 minutes in `apps/web/vercel.json` and add it to `apps/web/cron-tester.ts`
- [X] T075 [US3] Export the pack booking service and its repositories from `packages/platform/libraries/bookings.ts`, and add NestJS providers in `apps/api/v2/src/lib/repositories/` and `apps/api/v2/src/lib/services/session-pack-booking.service.ts`. Wire them into `regular-booking.service.ts` and `booking-cancel.service.ts` in `apps/api/v2/src/lib/services/`, and `regular-booking.module.ts` and `booking-cancel.module.ts` in `apps/api/v2/src/lib/modules/`
- [X] T076 [US3] Add tests that rescheduling and cancelling a pack booking through API v2 keep the balance correct, in `apps/api/v2/src/platform/bookings/2024-08-13/controllers/e2e/reschedule-bookings.e2e-spec.ts` and `user-bookings.e2e-spec.ts` in the same folder

**Checkpoint**: Any later change to a pack booking keeps the balance correct. All existing booking tests pass unchanged.

---

## Phase 5: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A holder proves their email once and books without paying.

**Independent Test**: With an active purchase, book a covered paid event type; no payment is requested, the booking is paid and the balance falls by one (quickstart scenarios 2 and 3).

### Tests for User Story 2

- [X] T077 [P] [US2] Write `SP/services/SessionPackEmailProofService.integration-test.ts`: code expiry, attempt limit, database limits per email and requester without Unkey, `challengeId` required, token replaced when a proof is added, 90-day sliding expiry, link proof limited to one purchase, access ended by removal, account proof only for verified emails
- [X] T078 [P] [US2] Write `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.integration-test.ts`: the refusals in quickstart scenario 3, `paid: true` and `metadata.packPurchaseId` ignored, existing limits, notice and confirmation rules still applied (FR-026), an existing unpaid booking not returned for a pack request (research F9), session released when creation fails, dry run
- [X] T079 [P] [US2] Write `packages/trpc/server/routers/publicViewer/sessionPacks/sessionPacks.integration-test.ts`: identical responses for known, unknown and blocked emails (FR-018), and the flag-off behaviour in contracts/trpc.md

### Codes, proofs and public router (PR 11)

- [X] T080 [US2] Create `SP/repositories/PrismaSessionPackEmailProofRepository.ts` and `SP/services/SessionPackEmailProofService.ts` with their DI files, per research R4: request and confirm codes, link proofs, forget browser, resolve a `ProofContext`. Implements, as defined in data-model.md, `SessionPackEmailChallenge.codeHash`, `SessionPackEmailChallenge.requesterHash`, `SessionPackEmailChallenge.attempts`, `SessionPackEmailChallenge.expiresAt`, `SessionPackEmailProof.browserTokenHash`, `SessionPackEmailProof.accessId` and `SessionPackEmailProof.expiresAt`. Send codes with `sendEmailVerificationCode` from `packages/emails/auth-email-service.ts`
- [X] T081 [P] [US2] Create `SP/lib/proof-transport.ts` and `SP/lib/proof-transport.test.ts`: set, read and clear the `HttpOnly` cookie, and read the `x-cal-pack-proof` header
- [X] T082 [US2] Enable purchase limits: accept `SessionPack.maxPurchasesPerEmail` (data-model.md) in `SP/services/SessionPackService.ts` and the editor, and in `startCheckout` in `SP/services/SessionPackPurchaseService.ts` require proof from every buyer before checking the limit (FR-012, research R11). Add the confirmation step to `apps/web/modules/session-packs/views/session-pack-sales-view.tsx` and cases to `SP/services/SessionPackPurchaseService.integration-test.ts`
- [X] T083 [US2] Create `SP/services/SessionPackAccessService.ts` with its DI files and `SP/services/SessionPackAccessService.test.ts`: `openLink`, `getManaged` (pack, balance, expiry and usable event types for now), `forBooker` in FR-022 order with a fixed number of queries, and `bookingLabel`
- [X] T084 [US2] Add `isEventTypeCovered`, `requestEmailCode`, `confirmEmailCode`, `forgetBrowser`, `forBooker`, `openLink`, `getManaged` and `bookingLabel` to `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts`, with proof, inputs and limits as in contracts/trpc.md

### Booking with a pack (PR 13)

- [X] T085 [US2] Add the new-booking rows of the `resolveCoverage` table to `SP/services/SessionPackBookingService.ts`. In `packages/features/bookings/lib/service/RegularBookingService.ts`, return an existing booking only when it holds a session of the same purchase (research R5)
- [X] T086 [US2] Let a code-based proof, but not a link proof, satisfy email verification in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/checkIfBookerEmailIsBlocked.ts` (FR-020)
- [X] T087 [US2] In `apps/web/pages/api/book/event.ts`, remove `sessionPackPurchaseUid` and `metadata.packPurchaseId` from the body, resolve the proof, and pass both in `bookingMeta.sessionPack`
- [X] T088 [US2] Add `metadata.packPurchaseId` from the redemption to `BOOKING_CREATED` payloads only, in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleConfirmation.ts`, without storing it on the booking (research R7). Add cases to `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.integration-test.ts`

### Booker, embed and other screens (PR 14)

- [X] T089 [P] [US2] Create `apps/web/modules/session-packs/hooks/useSessionPackProof.ts` and `apps/web/modules/session-packs/hooks/useBookerSessionPacks.ts`. In an embed, keep the token in the iframe's own storage and send it in the `x-cal-pack-proof` header
- [X] T090 [US2] Create `apps/web/modules/session-packs/components/ConfirmEmailInvitation.tsx` (using the existing `VerifyCodeDialog`), `apps/web/modules/session-packs/components/SessionPackPanel.tsx` with a "forget this browser" action, and `apps/web/modules/session-packs/components/SessionPackPanel.test.tsx` covering the Booker states in contracts/ui.md
- [X] T091 [US2] Pass the selected purchase from the form to the request through `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`, `packages/platform/atoms/hooks/bookings/useHandleBookEvent.ts` (one optional value) and `apps/web/modules/bookings/hooks/useBookings.ts`
- [X] T092 [US2] Integrate the panel in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `apps/web/modules/bookings/components/BookerWebWrapper.tsx`, and hide the price in `apps/web/modules/bookings/components/event-meta/Details.tsx`. Handle the `pack` query parameter, an email change, one code for both needs, refusal at submit without falling back to payment, and reschedules
- [X] T093 [US2] Create a first Manage pack page in `apps/web/modules/session-packs/views/manage-pack-view.tsx` and `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`, with pack, balance, expiry and "Book with this pack" for each usable event type
- [X] T094 [P] [US2] Show the `bookingLabel` result on `apps/web/modules/bookings/views/bookings-single-view.tsx`, and in `apps/web/components/booking/CancelBooking.tsx` tell a proven client when a returned session could not be used
- [X] T095 [P] [US2] Add `paidWithPack` with a batch lookup to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and its test `get.handler.integration-test.ts`, and show the badge in `apps/web/components/booking/BookingListItem.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`

### Booking emails (PR 15)

- [X] T096 [US2] Add an optional `sessionPackContext` argument, separate from `CalendarEvent`, to the scheduled, requested, rescheduled, cancelled and declined functions in `packages/emails/email-manager.ts`. Render it in `packages/emails/src/templates/BaseScheduledEmail.tsx`, with the balance and own link only for the person who booked, and extend `packages/emails/email-manager.test.ts` for each recipient type
- [X] T097 [US2] Build the context from the redemption with a new `getEmailContext` in `SP/services/SessionPackBookingService.ts`, and pass it from `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, `packages/features/bookings/lib/handleConfirmation.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`, and `confirm.handler.ts` and `requestReschedule.handler.ts` in `packages/trpc/server/routers/viewer/bookings/`
- [X] T098 [US2] Add quickstart scenarios 2–4 to `apps/web/playwright/session-packs.e2e.ts`, and the embed flow with third-party cookies blocked to `packages/embeds/embed-core/playwright/tests/session-packs.e2e.ts`

**Checkpoint**: Hosts can sell packs for their own event types, and clients can book, reschedule and cancel with them.

---

## Phase 6: User Story 4 - Coordinator sells a practice-wide pack (Priority: P2) (PR 16)

**Goal**: One pack covers colleagues' event types, each with its owner's approval.

**Independent Test**: Add another user's event type, approve it as that user, then book it with a purchased pack (quickstart scenario 5).

### Tests for User Story 4

- [X] T099 [P] [US4] Write `SP/services/SessionPackApprovalService.integration-test.ts`: every status transition in data-model.md, only the event type's owner or a team admin or owner may decide, re-adding a removed event type starts at pending, duplicates start at pending, withdrawal blocks new bookings only, visibility enforced on save

### Implementation for User Story 4

- [X] T100 [US4] Create `SP/services/SessionPackApprovalService.ts` and its DI files: list requests, approve, decline, withdraw, each with an audit entry. Implements `SessionPackEventType.status`, `SessionPackEventType.decidedAt` and `SessionPackEventType.decidedByUserId` as defined in data-model.md
- [X] T101 [US4] Remove the own-event-types restriction from `SP/services/SessionPackService.ts`: check visibility for newly added rows, start others' event types as pending, and record `APPROVAL_REQUESTED` and `EVENT_TYPE_REMOVED`
- [X] T102 [US4] Search the whole instance in the `searchEventTypes` handler, using a visibility query (research F15) in `packages/features/eventtypes/repositories/eventTypeRepository.ts`, and add `listRequests` and `decideRequest`, in `packages/trpc/server/routers/viewer/sessionPacks/`
- [X] T103 [P] [US4] Create the "Approval requested" email in `packages/emails/templates/session-pack-approval-requested-email.ts`, `packages/emails/src/templates/SessionPackApprovalRequestedEmail.tsx` and `packages/emails/session-pack-email-service.ts`, and send it through a new `sessionPackApprovalRequested` task in `packages/features/tasker/tasks/` (the outbox belongs to purchases, so it is not used here)
- [X] T104 [US4] Create `apps/web/modules/session-packs/views/session-pack-requests-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/requests/page.tsx`, reachable without a payment app, stating that covered bookings bring no payment through Cal.diy
- [X] T105 [US4] Show approval status per event type in `apps/web/modules/session-packs/views/session-pack-editor-view.tsx`, with host name, username and avatar in `apps/web/modules/session-packs/components/EventTypePicker.tsx`
- [X] T106 [US4] Add quickstart scenario 5 to `apps/web/playwright/session-packs.e2e.ts`

**Checkpoint**: Practice-wide packs work, and nothing is bookable without approval (SC-006).

---

## Phase 7: User Story 6 - Pack owner manages holders (Priority: P2) (PR 16)

**Goal**: Owners see usage, record outside sales, correct balances and close purchases.

**Independent Test**: Add a holder manually, adjust the balance with a note, close the purchase, and check that it can no longer be used (quickstart scenario 7).

> Placed before US5 to follow plan.md, which delivers owner tools in PR 16 and members in PR 17. Both are P2 and independent.

### Tests for User Story 6

- [X] T107 [P] [US6] Write `SP/services/SessionPackPurchaseService.owner.integration-test.ts`: manual holder active at once with one email, adjustment refused without a note, total refused below sessions used, closure blocks new bookings only, access refused for practitioners who do not own the pack, only FR-040 fields for other practitioners' bookings

### Implementation for User Story 6

- [X] T108 [US6] Add `addHolder`, `adjustSessions`, `closePurchase`, `listPurchases` and `getPurchase` to `SP/services/SessionPackPurchaseService.ts`, with changes made under the purchase lock and audited. Implements `SessionPackPurchase.source`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.closedAt` and `SessionPackAuditEntry.note` as defined in data-model.md
- [X] T109 [US6] Add the five matching procedures, with paginated lists, to `packages/trpc/server/routers/viewer/sessionPacks/_router.ts`
- [X] T110 [US6] Create `apps/web/modules/session-packs/components/HoldersTable.tsx`, `HolderDetailsSheet.tsx`, `AddHolderDialog.tsx` and `AdjustSessionsDialog.tsx` in the same folder, show them on `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/page.tsx`, and list purchases still pending payment
- [X] T111 [US6] Add quickstart scenario 7 to `apps/web/playwright/session-packs.e2e.ts`

**Checkpoint**: Owners can replace their tracking sheet.

---

## Phase 8: User Story 5 - Holder checks the pack and adds people (Priority: P2) (PR 17)

**Goal**: Holders see balance and history and share the pack with up to five people.

**Independent Test**: Add a member, book as that member, remove them, and check that they can no longer see or use the pack (quickstart scenario 6).

### Tests for User Story 5

- [X] T112 [P] [US5] Write `SP/services/SessionPackAccessService.members.integration-test.ts`: two simultaneous additions cannot exceed five members, duplicates and the holder's own email refused in any letter case, a link alone or a member refused, removal ends link and booking access at once, re-adding changes the link, booking links only for the viewer's own bookings (FR-037)

### Implementation for User Story 5

- [X] T113 [US5] Add `addMember` and `removeMember` to `SP/services/SessionPackAccessService.ts`, with the audit entry and `MEMBERS_CHANGED` notification in one transaction. Implements `SessionPackAccess.role`, `SessionPackAccess.email`, `SessionPackAccess.linkNonce` and `SessionPackAccess.removedAt` as defined in data-model.md
- [X] T114 [US5] Extend `getManaged` in `SP/services/SessionPackAccessService.ts` with members and past and upcoming sessions, and add `addMember` and `removeMember` to `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts`
- [X] T115 [P] [US5] Create the "Members changed" email in `packages/emails/templates/session-pack-members-changed-email.ts`, `packages/emails/src/templates/SessionPackMembersChangedEmail.tsx` and `packages/emails/session-pack-email-service.ts`, and handle its kind in `SP/services/SessionPackNotificationService.ts`
- [X] T116 [US5] Add session history and `apps/web/modules/session-packs/components/MembersSection.tsx` to `apps/web/modules/session-packs/views/manage-pack-view.tsx`: ask for the buyer's code before changes, and tell the holder that members see all sessions
- [X] T117 [US5] Add quickstart scenario 6 to `apps/web/playwright/session-packs.e2e.ts`

**Checkpoint**: Families can share a pack without the host's help.

---

## Phase 9: User Story 7 - Recurring and seated bookings (Priority: P3) (PR 18)

**Goal**: A series uses one session per occurrence, and each seat uses its own session.

**Independent Test**: Book a series with exactly enough sessions and one with too few; book two seats in one class with different packs and cancel one (quickstart scenario 8, step 1).

### Tests for User Story 7

- [X] T118 [P] [US7] Extend `packages/features/bookings/lib/service/RecurringBookingService.session-packs.integration-test.ts` and `apps/web/pages/api/book/recurring-event.test.ts`: series of 8 with 5 left refused whole, series of 5 failing at the third uses two, elements naming different purchases refused, round robin series
- [X] T119 [P] [US7] Write `SP/services/SessionPackBookingService.seats.integration-test.ts`: two packs in one class, one seat cancelled, whole class cancelled, attendee moves to an empty and to an occupied slot, owner moves a class before and after it started, two classes combined with a duplicate attendee, last seat removed

### Implementation for User Story 7

- [X] T120 [US7] Reserve the whole series once, attach one session per occurrence on both paths (round robin first slot and loop), and release the rest in `finally`, in `packages/features/bookings/lib/service/RecurringBookingService.ts` and `packages/features/bookings/di/RecurringBookingService.module.ts`. Wire the same dependency in `apps/api/v2/src/lib/services/recurring-booking.service.ts` and `apps/api/v2/src/lib/modules/recurring-booking.module.ts`
- [X] T121 [US7] Strip pack fields from every element, require one purchase, and resolve the proof in `apps/web/pages/api/book/recurring-event.ts`
- [X] T122 [US7] Cap occurrences at sessions left in `apps/web/modules/bookings/components/event-meta/Occurences.tsx`, and pass the purchase in the recurring mapper in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`
- [X] T123 [US7] Attach per seat in `packages/features/bookings/lib/handleSeats/handleSeats.ts` and inside the `addSeatToBooking` transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. For the first seat, generate the reference before the booking in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Implements `SessionPackRedemption.seatReferenceUid` as defined in data-model.md
- [X] T124 [US7] Return by seat reference in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, and return every seat's session when a class is cancelled in `packages/features/bookings/lib/handleCancelBooking.ts`
- [X] T125 [US7] Add `moveSeats` to `SP/services/SessionPackBookingService.ts` and call it, per research R6, from `attendee/attendeeRescheduleSeatedBooking.ts`, `owner/moveSeatedBookingToNewTimeSlot.ts` and `owner/combineTwoSeatedBookings.ts` in `packages/features/bookings/lib/handleSeats/reschedule/`
- [X] T126 [US7] Detect removed seats in `SP/services/SessionPackReconciliationService.ts`
- [X] T127 [US7] Pass `sessionPackContext` to the seat email functions in `packages/emails/email-manager.ts`, giving other seat holders nothing, and add `metadata.packPurchaseId` to `BOOKING_CREATED` for seats in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T128 [US7] Only once T118–T127 pass, remove the refusal of recurring and seated event types from `SP/services/SessionPackBookingService.ts`, and add a recurring and a seated case to `apps/web/playwright/session-packs.e2e.ts`

**Checkpoint**: Packs work for every booking type.

---

## Phase 10: User Story 8 - Balance and expiry reminders (Priority: P3) (PR 18)

**Goal**: Holders are told once when a pack is nearly used up or about to expire.

**Independent Test**: Bring a purchase to one session left and another to seven days before expiry, and check that each sends one email (quickstart scenario 8, step 3).

### Tests for User Story 8

- [X] T129 [P] [US8] Write `SP/services/SessionPackNotificationService.reminders.integration-test.ts`: one "running low" email per occurrence, none for a one-session pack, one per series, one "expiring" email when the cron job runs twice, none when closed or used up

### Implementation for User Story 8

- [X] T130 [P] [US8] Create both emails in `packages/emails/templates/session-pack-running-low-email.ts`, `packages/emails/templates/session-pack-expiring-email.ts`, `packages/emails/src/templates/SessionPackRunningLowEmail.tsx`, `packages/emails/src/templates/SessionPackExpiringEmail.tsx` and `packages/emails/session-pack-email-service.ts`
- [X] T131 [US8] Evaluate "running low" once per booking request, after all sessions are attached, in `SP/services/SessionPackBookingService.ts`, and handle both kinds in `SP/services/SessionPackNotificationService.ts`. Occurrence keys follow `SessionPackNotification.occurrenceKey` in data-model.md
- [X] T132 [US8] Queue "expiring" notices for purchases 7 days from `SessionPackPurchase.expiresAt` (data-model.md) in `apps/web/app/api/cron/session-packs/route.ts`

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T133 [P] Delete email challenges older than 2 days and expired proofs in `apps/web/app/api/cron/session-packs/route.ts`, with a test in `apps/web/app/api/cron/session-packs/__tests__/route.test.ts`
- [X] T134 [P] Write `SP/__tests__/measurement.integration-test.ts`, which runs each query in the Measurement section of data-model.md and checks its result (FR-049)
- [X] T135 [P] Write `SP/__tests__/privacy.integration-test.ts`: after a full purchase, booking and cancellation, no one-time code, personal link or balance appears in audit entries, notification payloads, logs, webhook payloads, calendar events, ICS files or SMS (FR-043, FR-047)
- [X] T136 [P] Warn owners of packs with purchases before they delete their account, in `apps/web/modules/settings/my-account/profile-view.tsx`
- [X] T137 Test turning the flag off after sales in `apps/web/playwright/session-packs.e2e.ts`: pages return 404, pack bookings are refused, cancelling still returns the session (quickstart scenario 9)
- [X] T138 Measure `forBooker` against SC-007 with 1,000 purchases for one pack, check that its queries use the indexes in `packages/prisma/schema.prisma`, and record the result in the PR description
- [X] T139 Add a rollout check to `specs/001-session-packs/quickstart.md` for an existing user whose username is `packs` (research R10)
- [X] T140 Run the quickstart payment provider checks in the sandbox of each supported app and all manual scenarios in `specs/001-session-packs/quickstart.md`. Report any that could not be run, such as those without sandbox credentials
- [X] T141 Run every command under "Automated checks" in `specs/001-session-packs/quickstart.md`, compare with the T002 baseline, and confirm at least 80% coverage of new code

**Not a task here**: The migration that turns the flag on belongs to GA (2027-04-12) and must not be created with this work.

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational ─┬→ US1 (sell) ──────────────┐
                      └→ US3 (reschedule, cancel) ─┴→ US2 (book) ─┬→ US4 (practice-wide)
                                                                  ├→ US6 (owner tools)
                                                                  ├→ US5 (members)
                                                                  ├→ US7 (recurring, seats)
                                                                  └→ US8 (reminders)
                                                                        all → Polish
```

- **US1 and US3** depend only on Foundational and can run at the same time, except T074, which resends the notifications created by T053.
- **US2** needs US3 for safety and US1 for the public router, the sales page and purchases. T080 and T081 need only Foundational and can start earlier.
- **US4 and US6** can be built once US1 is done. Their "book with it" checks need US2.
- **US5** extends the page and service created in T083 and T093.
- **US7** needs US2 and US3. **US8** needs US2 and the cron route from T074.

### Within each phase

- Write tests first and check that they fail, then repositories, services, routers and pages.
- T005–T009 edit the same schema file, so do them in order, followed by T010.
- T067 → T068 → T069, and T085 → T086 → T088 all touch the booking service, so do them in order.
- T128 comes last in US7.

### Mapping to pull requests

| PR in plan.md | Tasks |
|---|---|
| 1 | T001–T012 |
| 2 | T013–T024 |
| 3 | T025–T030 |
| 4 | T031, T036–T038 |
| 5 | T032, T039–T046, and the mock part of T033 |
| 6 | T034, T047, T048, and the Stripe part of T033 |
| 7 | T035, T049–T051 |
| 8 | T052–T054 |
| 9 | T055–T057 |
| 10 | T058–T063 |
| 11 | T077, T079–T084 |
| 12 | T064–T076 |
| 13 | T078, T085–T088 |
| 14 | T089–T095, and T098 |
| 15 | T096, T097 |
| 16 | T099–T111 |
| 17 | T112–T117 |
| 18 | T118–T132 |

Keep each PR under 500 lines and 10 code files. PRs 2, 5, 11, 12, 14, 16 and 18 will probably need splitting; split PR 16 into US4 and US6, and PR 18 into recurring, seats and reminders. Polish tasks can be delivered as small separate PRs.

---

## Parallel Examples

Tasks listed together touch different files and have no unfinished dependency on each other.

| Phase | Tasks that can run together |
|---|---|
| Foundational | T011 and T012; then T013–T021 after T010 |
| US1 | T031–T035; then T047–T051 and T052 after T039; T059 and T062 at any time |
| US3 | T064–T066; then T071 and T072 |
| US2 | T077–T079; then T081 with T080; then T089, T094 and T095 after T084 |
| US4 | T099; T103 alongside T102 |
| US6 | T107 alongside US4 or US5 work |
| US5 | T112; T115 alongside T114 |
| US7 | T118 and T119; then recurring (T120–T122) alongside seats (T123–T126) |
| US8 | T129 and T130 |
| Polish | T133–T136 |

```bash
# User Story 1, once the provider contract (T039) is merged:
Task: "T047 Implement Stripe checkout in packages/app-store/stripepayment/lib/PaymentService.ts"
Task: "T048 Implement PayPal checkout in packages/app-store/paypal/lib/PaymentService.ts"
Task: "T049 Implement HitPay checkout in packages/app-store/hitpay/lib/PaymentService.ts"
Task: "T050 Implement BTCPay checkout in packages/app-store/btcpayserver/lib/PaymentService.ts"
```

---

## Implementation Strategy

### MVP

1. Complete Setup, Foundational and User Story 1, then **stop and validate** with quickstart scenario 1. This is the smallest increment that can be demonstrated, and matches the design-partner review milestone (2027-01-14).
2. Complete User Stories 3 and 2 before any real client buys a pack. Selling alone has no value to clients, so the smallest **releasable** product is US1 + US3 + US2.

### Incremental delivery

| Increment | Adds | Milestone |
|---|---|---|
| US1 | Create and sell | Design-partner review, 2027-01-14 |
| US3 + US2 | Book, reschedule, cancel | 2027-01-29 |
| US4 + US6 + US5 | Practices, owner tools, members | Beta, 2027-02-22 |
| US7 + US8 | Series, seats, reminders | Beta, 2027-02-22 |

Everything stays behind the `session-packs` flag, which is off by default.

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

1. **US3 comes before US2.** Both are P1, and plan.md requires this order for safety.
2. **US6 comes before US5.** Both are P2, and this follows the PR order in plan.md.
3. **Work on other people's event types moved from PR 4 to US4 (PR 16).** This keeps US1 small. Until then, packs accept only the owner's event types.
4. **Purchase limits are enabled in US2, not US1.** They need email confirmation; until then a limit cannot be saved.
5. **A basic Manage pack page arrives in US2 (PR 14).** Story 2, scenario 4 needs it. US5 adds members and history.
6. **Approval request emails use their own task, not the outbox,** because outbox rows require a purchase.
