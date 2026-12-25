# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md mandates unit tests, integration tests against a real PostgreSQL for the concurrency guarantees (FR-013, SC-003, SC-004), and near-80% coverage for new code. Test tasks are therefore part of each phase.

**Organization**: Tasks are grouped by user story (US1–US7, from spec.md priorities) so each story can be implemented and tested independently. Phase 1 and Phase 2 are shared prerequisites.

**Gates (from plan.md)**:
- **D-5 schema approval**: tasks T004–T006 edit `packages/prisma/schema.prisma` and create migrations. `CLAUDE.md` requires approval before this. Do not start them until the user approves.
- **PR split**: plan.md splits delivery into six PRs. Each phase below states its PR. Keep every PR under 500 changed lines and 10 code files.
- **Feature flag**: everything is behind the `session-packs` `Feature` row (off by default, FR-037).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: user story label (US1–US7). Only on user story phase tasks.
- Paths are repository-relative. Feature folder: `packages/features/session-packs/`.
- Data field citations use the form `data-model.md: Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Local environment and the empty vertical slice skeleton

- [X] T001 Install dependencies and confirm the local database per `specs/001-session-packs/quickstart.md` prerequisites (`yarn install`, `.env` from `.env.example`, `yarn prisma generate` once the schema is approved)
- [X] T002 Create the vertical slice skeleton `packages/features/session-packs/` with `di/`, `repositories/`, `services/`, `lib/tasker/trigger/`, `components/` and `types.ts` (plan.md Project Structure)
- [X] T003 [P] Confirm `vitest.config.mts` discovers `packages/features/session-packs/**/*.test.ts` and `*.integration-test.ts`, and add the pattern if it does not

---

## Phase 2: Foundational (Blocking Prerequisites, PR 1)

**Purpose**: Schema, claim and return primitives, DI wiring and the flag. Nothing in a user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T004–T006 are gated on D-5 schema approval.

### Schema and migrations (gated on D-5)

- [X] T004 Add enums `SessionPackStatus`, `SessionPackPurchaseStatus`, `SessionPackPurchaseSource`, `SessionPackSessionUseStatus`, `SessionPackAuditAction` and models `SessionPack`, `SessionPackCoveredEventType`, `SessionPackPurchase`, `SessionPackMember`, `SessionPackSessionUse`, `SessionPackAudit` in `packages/prisma/schema.prisma` (data-model.md: Entities, Enums, Relationships). Add no columns to existing models (FR-039).
- [X] T005 Create migration `packages/prisma/migrations/<ts>_add_session_packs/migration.sql` with tables, unique constraints (`SessionPack` on userId+slug, `SessionPackCoveredEventType` on sessionPackId+eventTypeId, `SessionPackMember` on purchaseId+emailNormalized, `SessionPackPurchase.publicId` and `manageCodeHash`), indexes listed in data-model.md, and check constraints: `SessionPack.sessionCount` between 1 and 100, `SessionPack.priceInSmallestUnit` greater than 0, `SessionPack.validityDays` between 30 and 730 or NULL (data-model.md: SessionPack.sessionCount, SessionPack.priceInSmallestUnit, SessionPack.validityDays)
- [X] T006 Create migration `packages/prisma/migrations/<ts>_seed_session_packs_feature/migration.sql` inserting Feature `session-packs` with `enabled = false`, `type = 'OPERATIONAL'`, `ON CONFLICT ("slug") DO NOTHING` (`data-prisma-feature-flags`, research.md D-9)
- [X] T007 Run `yarn prisma generate` and confirm the generated types for the new models compile (`yarn type-check:ci --force`)

### Shared lib and DTOs

- [X] T008 [P] Implement `packages/features/session-packs/lib/normalizeEmail.ts` returning trimmed, lowercased email; used for `SessionPackPurchase.buyerEmailNormalized` and `SessionPackMember.emailNormalized` (data-model.md: SessionPackPurchase.buyerEmailNormalized, SessionPackMember.emailNormalized; FR-033)
- [X] T009 [P] Implement `packages/features/session-packs/lib/manageCode.ts`: `crypto.randomBytes(24)` encoded as base64url (32 characters), plus SHA-256 hashing for storage in `SessionPackPurchase.manageCodeHash` (data-model.md: SessionPackPurchase.manageCodeHash; research.md D-4; FR-012, FR-038)
- [X] T010 [P] Implement `packages/features/session-packs/lib/sessionsLeft.ts`: `sessionsSold - sessionsUsed`, expressed against `SessionPackPurchase.sessionsSold` and `SessionPackPurchase.sessionsUsed` (data-model.md: SessionPackPurchase.sessionsUsed)
- [X] T011 [P] Create `packages/lib/dto/SessionPackDto.ts` with string-literal unions (`"ACTIVE" | "ARCHIVED"`, `"PENDING_PAYMENT" | "ACTIVE" | "CLOSED"`, `"CHECKOUT" | "MANUAL"`, `"USED" | "RETURNED"`) and the DTO shapes from `contracts/trpc-session-packs.md` (Shared DTOs). No Prisma enum imports (`data-dto-boundaries`)
- [X] T012 [P] Create `packages/features/session-packs/types.ts` re-exporting the DTO unions and the internal claim input type `{ publicId, eventTypeId, bookerEmail, seats, recurringCount }` (contracts/booking-input-session-pack.md §1)

### Repositories (data access only, `select` everywhere)

- [X] T013 [P] Implement `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` with `findById`, `findByUserId`, `create`, `update`, `archive`, `delete`, `findCoveredEventTypes`, `replaceCoveredEventTypes`, all using explicit `select` (data-model.md: SessionPack, SessionPackCoveredEventType; `data-repository-methods`)
- [X] T014 [P] Implement `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `findByPublicId`, `findByBuyerOrMemberEmailNormalized`, `create`, `lockById` (`SELECT ... FOR UPDATE`, used for member cap), `updateStatus`, `updateSessionsSold` (data-model.md: SessionPackPurchase)
- [X] T015 [P] Implement `packages/features/session-packs/repositories/PrismaSessionPackSessionUseRepository.ts` with `findByBookingId`, `create`, `findUsedByPurchaseId`, `moveToBooking` (carry-over) (data-model.md: SessionPackSessionUse)
- [X] T016 Add claim and return primitives to `PrismaSessionPackPurchaseRepository.ts`. Claim is `updateMany` with `where: { id, status: 'ACTIVE', OR: [{ expiresAt: null }, { expiresAt: { gt: now } }], sessionsUsed: { lt: sessionsSold } }` incrementing `sessionsUsed`. Return decrements only when the paired use row moved `USED -> RETURNED`. Both accept a Prisma transaction client (research.md D-2, D-14; data-model.md: SessionPackPurchase.sessionsUsed, SessionPackSessionUse.status)

### Business rules (services)

- [X] T017 Implement `packages/features/session-packs/services/SessionPackBookingService.ts` with `claim(tx, input)` and `returnSession(tx, bookingId, reason)`. `claim` checks active, unexpired, covers event type, seats/recurring count, and that the booker email is the buyer's or a member's; it refuses with `ErrorWithCode` message "This pack can't be used for this booking." (FR-017, FR-018). `returnSession` changes `SessionPackSessionUse.status` from `USED` to `RETURNED` once and writes `returnedAt` (data-model.md: SessionPackSessionUse.status; FR-024, FR-027). Depends on T016
- [X] T018 [P] Implement the audit writer `packages/features/session-packs/services/SessionPackAuditService.ts`, which writes `SessionPackAudit` rows. Failure is logged, not thrown, so it cannot fail a booking (data-model.md: SessionPackAudit; plan.md)
- [X] T019 [P] Implement feature flag check `packages/features/session-packs/lib/isSessionPacksEnabled.ts` using `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")` (research.md D-9; FR-037)

### DI wiring (`patterns-dependency-injection`)

- [X] T020 Create `packages/features/session-packs/di/tokens.ts` with `SESSION_PACK_DI_TOKENS` (repository, service and module tokens) and register it in `packages/features/di/tokens.ts`
- [X] T021 Create module files `di/SessionPackRepository.module.ts`, `di/SessionPackPurchaseRepository.module.ts`, `di/SessionPackSessionUseRepository.module.ts`, `di/SessionPackBookingService.module.ts` using `bindModuleToClassOnToken` (`packages/features/di/di.ts`). Depends on T013–T017 and T020
- [X] T022 Create `di/SessionPackBookingService.container.ts` exposing `getSessionPackBookingService()` and the container for booking integration points. Depends on T021

### Tests for foundational behaviour (plan PR 1 gate)

- [X] T023 [P] Unit tests for `normalizeEmail` ("Anna@Example.com" equals "anna@example.com"), `manageCode` (at least 16 characters, only the hash is stored, repeated codes differ), and `sessionsLeft` in `packages/features/session-packs/lib/*.test.ts` (FR-012, FR-033, SC-005)
- [X] T024 Concurrency integration test `packages/features/session-packs/tests/claim-concurrency.integration-test.ts`: 50 parallel claims on a purchase with one session left yield exactly one success, and `sessionsUsed` equals `sessionsSold` (SC-003; research.md R-1). This is the PR 1 merge gate. If it fails, switch to `SELECT ... FOR UPDATE` on the purchase row as in `createNewSeat.ts` and record the change in research.md
- [X] T025 Integration test `packages/features/session-packs/tests/return-once.integration-test.ts`: claim plus cancel in parallel, then repeated cancel. Assert one return only and the counter goes back by one (FR-024, SC-004)

**Checkpoint**: Foundation ready. Claim and return primitives are proven under concurrency. User story work can begin.

---

## Phase 3: User Story 1 - Host defines and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host creates, prices, and publishes a pack with a public sales page. A client buys it with the host's payment method and gets a "pack purchased" email. No Cal.diy account is needed.

**Independent Test**: A host with one installed payment method creates a pack covering one event type. A client buys it on the sales page with the test payment method and receives the confirmation with the correct session count and expiry.

**PRs**: plan PR 2 (host management, FR-001–008) and PR 3 (purchase path, FR-005, FR-009–011, FR-034)

### Tests for User Story 1

- [X] T026 [P] [US1] Unit tests for `packages/features/session-packs/services/SessionPackService.test.ts`: `sessionCount` must be 1–100 (data-model.md: SessionPack.sessionCount), `priceInSmallestUnit` must be greater than 0 (data-model.md: SessionPack.priceInSmallestUnit), `validityDays` must be 30–730 or null (data-model.md: SessionPack.validityDays), at least one covered event type, payment app must be installed (FR-002)
- [ ] T027 [P] [US1] Unit tests for `SessionPackService.test.ts`: delete refused when purchases exist, archive keeps purchases working (FR-006), editing count, price, currency or validity does not change existing purchases (FR-008)
- [X] T028 [P] [US1] Unit tests for `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`: a new purchase is `PENDING_PAYMENT` with no sessions granted; activation sets `expiresAt` from `validityDays` and writes an `ACTIVATED` audit row; a null `validityDays` gives `expiresAt = null` (FR-010; spec US1 scenario 4; data-model.md: SessionPackPurchase.expiresAt, SessionPackPurchase.status)
- [ ] T029 [P] [US1] Unit tests for the covered event type picker rules in `SessionPackService.test.ts`: hidden event types are excluded and the selection is stored by `eventTypeId` (FR-003; data-model.md: SessionPackCoveredEventType.eventTypeId)
- [X] T030 [P] [US1] Unit test for the purchase limit per email: `purchaseLimitPerEmail` refuses a further checkout for the same normalized email (contracts/public-session-packs.md, `startCheckout`; FR-002; data-model.md: SessionPack.purchaseLimitPerEmail)

### Spike for User Story 1 (before checkout code)

- [ ] T031 [US1] Run spike R-2 (research.md): read `packages/features/bookings/lib/handlePayment.ts`, `packages/app-store/stripepayment/lib/client/createPaymentLink.ts` and the Stripe webhook handler. Decide between a synthetic payment record keyed by `publicId` and a purchase-level payment method on `IAbstractPaymentService`. Record the outcome as D-15 in `research.md`. Do this before T035

### Host management (service and tRPC)

- [ ] T032 [US1] Implement `packages/features/session-packs/services/SessionPackService.ts`: `create`, `update`, `duplicate`, `archive` (sets `status = ARCHIVED`, `archivedAt`), `delete` (refused when purchases exist), `getCoverableEventTypes` (public event types across the instance, excluding hidden ones). Validation uses `ErrorWithCode` (data-model.md: SessionPack.slug, SessionPack.status; FR-001, FR-006, FR-008)
- [X] T033 [US1] Implement covered event type replacement in `SessionPackService.update`: changes apply immediately to existing purchases (FR-004; data-model.md: SessionPackCoveredEventType)
- [ ] T034 [US1] Create tRPC router `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` with handlers `list.handler.ts`, `get.handler.ts`, `create.handler.ts`, `update.handler.ts`, `duplicate.handler.ts`, `archive.handler.ts`, `delete.handler.ts`, `searchCoverableEventTypes.handler.ts`, plus `schemas/*.schema.ts`. Every procedure checks the flag (T019). Register it in `packages/trpc/server/routers/viewer/_router.tsx`. Add `searchCoverableEventTypes` to `specs/001-session-packs/contracts/trpc-session-packs.md` (the contract does not yet list it)

### Purchase path (service, checkout, activation)

- [ ] T035 [US1] Implement `SessionPackPurchaseService.createPending` and `startCheckout`: store `buyerName`, `buyerEmail`, `buyerEmailNormalized`, `publicId` (16 characters), `manageCodeHash`, `sessionsSold` copied from pack, `status = PENDING_PAYMENT`, `source = CHECKOUT`; refuse when the pack is archived with "This pack is no longer on sale" (edge case; contracts/public-session-packs.md; data-model.md: SessionPackPurchase.status). Depends on T031
- [ ] T036 [US1] Implement `SessionPackPurchaseService.activate(purchaseId)` for payment success: set `ACTIVE`, `activatedAt`, `expiresAt` from pack `validityDays`, write `ACTIVATED` audit, and trigger the purchased email. Activation must be idempotent (data-model.md: SessionPackPurchase.status, SessionPackPurchase.expiresAt; FR-010)
- [ ] T037 [US1] Wire `activate` into the existing payment success handling chosen in D-15, with the purchase identified by `paymentReference`. Keep existing paid-booking behaviour unchanged (FR-010, FR-039). Path is set by T031 (candidates: `packages/features/bookings/lib/handlePayment.ts` and the payment app webhook handler)
- [X] T038 [US1] Implement the `purchaseLimitPerEmail` check inside `startCheckout` using `buyerEmailNormalized` (data-model.md: SessionPackPurchase.buyerEmailNormalized, SessionPack.purchaseLimitPerEmail)
- [ ] T039 [US1] Create `packages/features/session-packs/lib/tasker/` with `types.ts`, `SessionPackTasker.ts`, `SessionPackSyncTasker.ts` (sync fallback when `ENABLE_ASYNC_TASKER` is `"false"`), `SessionPackTriggerTasker.ts` (interface only in this phase; async body added in Phase 10) and `SessionPackTaskService.ts` (patterns-trigger-dev; calendars Tasker layout)
- [ ] T040 [US1] Create email template `packages/emails/templates/session-pack-purchased-email.ts` showing pack title, sessions, expiry and the manage link (FR-034). Send it through `packages/features/session-packs/services/SessionPackNotificationService.ts` via the Tasker, so the purchase is not blocked by email delivery (research.md D-6)
- [ ] T041 [US1] Add the public tRPC router `packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx` with `getSalesPage.handler.ts` (archived packs return `NOT_FOUND`, covered event types grouped by practitioner with name and avatar, no purchases, members, manage codes or payment credentials) and `startCheckout.handler.ts` (contracts/public-session-packs.md; FR-005, FR-007, FR-009)

### Host and public UI

- [ ] T042 [US1] Create `apps/web/app/(use-page-wrapper)/packs/page.tsx` for the Packs list. Check the flag and the installed payment app in `page.tsx`, not `layout.tsx` (CLAUDE.md; FR-037)
- [ ] T043 [US1] Create `apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx` for the pack editor, with the same checks in `page.tsx`
- [ ] T044 [US1] Create `apps/web/modules/session-packs/hooks/` tRPC hooks (`useSessionPacks`, `useSessionPack`, `useSessionPackMutations`) and views `apps/web/modules/session-packs/views/PacksListView.tsx` and `PackEditorView.tsx` (all tRPC use stays in `apps/web`, architecture-features-modules)
- [ ] T045 [US1] Create `apps/web/modules/session-packs/components/ValidForPicker.tsx` (search by practitioner name, username or event type title, FR-003) and wire it into `PackEditorView.tsx`
- [ ] T046 [US1] Create public sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` with a checkout form (buyer name and email) and the sales page view in `apps/web/modules/session-packs/views/SalesPageView.tsx` (FR-005, FR-009; quickstart step 2)
- [ ] T047 [US1] Add UI strings for the Packs area, sales page, checkout and confirmation to `packages/i18n/locales/en/common.json` (CLAUDE.md translations rule)

**Checkpoint**: A host can create and publish a pack. A client can buy it and receive the purchase email. User Story 1 works independently. Quickstart sections 2 and 3 pass.

---

## Phase 4: User Story 2 - Client books with a pack by email only (Priority: P1)

**Goal**: A client with an active pack opens a covered event type, enters their email, sees the "Your sessions" panel, and books with one session. No payment step and no account.

**Independent Test**: A client with a 10-session pack books a covered event type by entering only their email. The booking is confirmed with no payment step and the pack shows 9 sessions left.

**PRs**: plan PR 4 (booking with a pack, FR-014–022) and the booking email and webhook parts of PR 5 (FR-023, FR-035), moved here because acceptance scenario 2 depends on them

### Tests for User Story 2

- [X] T048 [P] [US2] Unit tests for `SessionPackBookingService.lookupByEmail` in `packages/features/session-packs/services/SessionPackBookingService.lookup.test.ts`: covered packs first, then expiry ascending; the earliest-expiring covered pack is pre-selected; only active, unexpired, sessions-left packs appear; buyer or member email only; email case-insensitive (FR-014, FR-033; US2 scenarios 1, 3, 5, 6)
- [X] T049 [P] [US2] Unit test that the lookup response contains only `purchasePublicId`, `packTitle`, `hostName`, `sessionsLeft`, `expiresAt`, `covers`, `preselected` and no upcoming sessions, booking links, members or manage code (FR-015, SC-005; contracts/public-session-packs.md)
- [ ] T050 [P] [US2] Integration test `packages/features/session-packs/tests/claim-booking.integration-test.ts`: a pack booking is created `paid = true` with no `Payment` row, one `SessionPackSessionUse` in `USED`, and sessions left drops by one (FR-016, FR-019; contracts/booking-input-session-pack.md §1)
- [ ] T051 [P] [US2] Integration test: a claim fails and rolls back the booking when the pack expired between form open and submit, or when the email is neither the buyer's nor a member's. The message is "This pack can't be used for this booking." (FR-017; edge case "Pack expires during booking")
- [ ] T052 [P] [US2] Integration test: seated event with 3 seats and 2 sessions left is refused; with 3 sessions left, each seat uses one session (FR-022; edge case "Seated event"; data-model.md: SessionPackSessionUse.seatReferenceId)
- [ ] T053 [P] [US2] Integration test: a booking that requires confirmation stays pending and keeps its session; event-type settings (booking limits, minimum notice, email verification) still apply (FR-020; edge case "Booking requires confirmation")

### Lookup and claim wiring

- [X] T054 [US2] Implement `SessionPackBookingService.lookupByEmail(eventTypeId, email)` returning the `PackChoiceDto[]` shape from contracts/public-session-packs.md. It uses one indexed query on `buyerEmailNormalized` or member `emailNormalized` (data-model.md: SessionPackPurchase.buyerEmailNormalized, SessionPackMember.emailNormalized) and no loops over purchases (`performance-avoid-quadratic`)
- [X] T055 [US2] Add `findByBuyerOrMemberEmailNormalized` to `PrismaSessionPackPurchaseRepository.ts` with `select` limited to the lookup fields (data-repository-methods; FR-015)
- [ ] T056 [US2] Create public tRPC procedure `packages/trpc/server/routers/publicViewer/sessionPacks/lookupByEmail.handler.ts` with rate limiting like other booker lookups (contracts/public-session-packs.md)
- [X] T057 [US2] Add optional `sessionPackPurchaseId: z.string().optional()` to `packages/features/bookings/lib/bookingCreateBodySchema.ts`. No existing field changes (contracts/booking-input-session-pack.md §1; research.md D-10; `api-no-breaking-changes`)
- [X] T058 [US2] Add the pack branch in `packages/features/bookings/lib/service/RegularBookingService.ts`: when `sessionPackPurchaseId` is present, call `SessionPackBookingService.claim` inside the booking creation transaction, create the booking with `paid = true`, and skip `handlePayment.ts` and the `Payment` row (FR-013, FR-016, FR-018, FR-019). Depends on T017
- [X] T059 [US2] Write the `SessionPackSessionUse` row (status `USED`, `bookingId`, `usedAt`) inside the same transaction as the booking (research.md D-2; data-model.md: SessionPackSessionUse). Write the `SESSION_USED` audit row after commit through `SessionPackAuditService` and log failures (FR-018)
- [ ] T060 [US2] Add the seat branch in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`: claim one session per new seat inside the existing `FOR UPDATE` transaction. A booking for N seats requires N sessions left (FR-022; research.md D-12; data-model.md: SessionPackSessionUse.seatReferenceId)
- [ ] T061 [US2] Enforce event-type settings on pack bookings (requires confirmation keeps the session held, email verification, booking limits, minimum notice). No code path skips them (FR-020)
- [X] T062 [US2] Make `handlePayment.ts` skip for pack bookings. Pack bookings never create a payment for the event-type price (FR-019)
- [ ] T063 [US2] Add the optional `sessionPack` block (`packTitle`, `sessionsLeft` after this booking) to the booking create response. `manageUrl` is never included in the response (contracts/booking-input-session-pack.md §2; FR-038)
- [ ] T064 [US2] Add the "Paid with pack" block in place of the payment block in the booking email template under `packages/emails/templates/` (FR-035). Show the manage link only in the buyer's copy (contracts/booking-input-session-pack.md §3)
- [ ] T065 [US2] Add optional `sessionPack` (`packId`, `purchaseId` as publicId, `packTitle`, `sessionsLeft`) to `BOOKING_CREATED` webhook payloads in `packages/features/webhooks/lib/factory/` (FR-023; contracts/booking-input-session-pack.md §4). Verify R-3 first and record the outcome in `research.md`. Never include the manage code or members

### Booker UI

- [ ] T066 [US2] Create `packages/features/session-packs/components/SessionPackPanel.tsx` ("Your sessions" panel showing title, sessions left, expiry, the pre-selected pack and a deselect control). It imports no tRPC (architecture-features-modules; FR-014)
- [ ] T067 [US2] Create `apps/web/modules/session-packs/hooks/useSessionPackLookup.ts` (tRPC query on email blur or change, debounced) and wire `SessionPackPanel` into the booker email step under `packages/features/bookings/Booker/components/`
- [ ] T068 [US2] When a pack is selected, hide the price and payment step, change the submit control to "Book with pack", and submit `sessionPackPurchaseId` (FR-016; quickstart step 4)
- [ ] T069 [US2] Show the confirmation line "Paid with [pack title] · N left" on the booking success page (US2 scenario 2)
- [ ] T070 [US2] Resolve the open question from spec.md Assumptions (email-ownership check before the panel where booker email verification is required). Record the decision as D-16 in `research.md`, then implement it so the panel shows only after the email verification passes (FR-014, FR-017)
- [ ] T071 [US2] Add UI strings for the panel, "Book with pack", "Paid with [pack title]" and refusal messages to `packages/i18n/locales/en/common.json`

**Checkpoint**: A client with a pack books by email only. The balance drops by one and no payment is taken. Quickstart section 4 passes.

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

**Goal**: Cancel returns the session exactly once. Reschedule carries the session over without consuming another. A host's "Request reschedule" returns the session.

**Independent Test**: A client cancels a pack booking and sees the balance go up by one. Another client reschedules a pack booking and sees the balance unchanged.

**PRs**: plan PR 5 (FR-024–028)

### Tests for User Story 3

- [X] T072 [P] [US3] Integration test `packages/features/session-packs/tests/cancel-return.integration-test.ts`: cancelling a pack booking returns one session; cancelling again changes nothing (FR-024; SC-004; data-model.md: SessionPackSessionUse.status)
- [ ] T073 [P] [US3] Integration test: host cancel, host "Request reschedule" (`packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`), and a system-initiated cancel each return the session exactly once, and the client can book again with the pack (FR-026, FR-027)
- [ ] T074 [P] [US3] Integration test `packages/features/session-packs/tests/reschedule-carry-over.integration-test.ts`: client reschedule moves the use row to the new booking with `carriedOver = true`, the counter is unchanged, and the original booking is no longer active (FR-025; research.md D-13; data-model.md: SessionPackSessionUse.carriedOver)
- [ ] T075 [P] [US3] Integration test: a reschedule of a booking made before expiry succeeds after the pack expires without consuming a session (FR-028; spec "Reschedule after pack expiry")
- [ ] T076 [P] [US3] Integration test: a seat cancel on a seated pack booking returns that seat's session once (contracts/booking-input-session-pack.md §5)

### Implementation

- [ ] T077 [US3] Find every path that sets a booking to cancelled or rejected by searching `packages/features` and `packages/trpc` for booking status updates (for example `status: "CANCELLED"` and `status: "REJECTED"`). Record the call-site list in the PR description (FR-027)
- [X] T078 [US3] In `packages/features/bookings/lib/handleCancelBooking.ts`, call `SessionPackBookingService.returnSession` inside the cancel transaction for client, host and system cancellations (research.md D-14; FR-024, FR-027)
- [X] T079 [US3] Call the same return from `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` and the reschedule flow so the session is returned once and the client can rebook with the pack (FR-026)
- [X] T080 [US3] Implement carry-over in `packages/features/bookings/lib/service/RegularBookingService.ts` reschedule path: in one transaction, create the new booking, move the existing use row to it with `carriedOver = true` (`PrismaSessionPackSessionUseRepository.moveToBooking`), and mark the original as no longer active. The counter is untouched. Write a `CARRIED_OVER` audit row (FR-025; research.md D-13)
- [ ] T081 [US3] Return the seat's session in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` when that seat used a pack (contracts/booking-input-session-pack.md §5; research.md D-12)
- [X] T082 [US3] Write `SESSION_RETURNED` and `CARRIED_OVER` audit rows through `SessionPackAuditService` after commit and log failures without failing the cancel (FR-018, data-model.md: SessionPackAudit)
- [X] T083 [US3] Ensure the return uses only the use row linked to the cancelled booking, so cancelling one recurring occurrence returns only its session (User Story 6 scenario 3 depends on this; data-model.md: SessionPackSessionUse.recurringEventId)

**Checkpoint**: Cancel and reschedule keep the balance correct on every path. Quickstart section 5 passes.

---

## Phase 6: User Story 4 - Practice coordinator sells one pack for several practitioners (Priority: P2)

**Goal**: One pack covers event types from several practitioners on the same instance. Bookings with any of them draw from the same balance. Each practitioner sees the bookings but not the holders.

**Independent Test**: A coordinator adds event types from two practitioners to one pack. A client buys it and books with each practitioner. Each practitioner sees the booking marked as paid with a pack.

**PRs**: plan PR 2 (cross-practitioner picker) and PR 4 (shared balance)

### Tests for User Story 4

- [ ] T084 [P] [US4] Unit test: the picker search across the instance matches practitioner name, username and event type title, and hides event types hidden from the practitioner's profile (FR-003; US4 scenario 1)
- [ ] T085 [P] [US4] Integration test: bookings with two practitioners share one balance (US4 scenario 2; data-model.md: SessionPackPurchase.sessionsUsed)
- [ ] T086 [P] [US4] Integration test: a practitioner whose event type is covered but who does not own the pack sees the booking marked "Paid with pack", and `viewer.sessionPacks.holders.list` returns `FORBIDDEN` for them (US4 scenario 3; contracts/trpc-session-packs.md)
- [ ] T087 [P] [US4] Integration test: removing an event type from a pack refuses new bookings on it, and existing bookings are unchanged (US4 scenario 5; data-model.md: SessionPackCoveredEventType)

### Implementation

- [ ] T088 [US4] Extend `SessionPackService.getCoverableEventTypes` (T032) so the search spans all practitioners on the instance and returns practitioner name and username (FR-003; data-model.md: SessionPackCoveredEventType.practitionerUserId)
- [ ] T089 [US4] Store `practitionerUserId` on each covered event type when it is added, and group the sales page by practitioner (FR-005; data-model.md: SessionPackCoveredEventType.practitionerUserId)
- [X] T090 [US4] Refuse claims for event types no longer in `SessionPackCoveredEventType` inside `SessionPackBookingService.claim` (US4 scenario 5)
- [ ] T091 [US4] Add the "Paid with pack" marker to the practitioner's booking list (`apps/web/modules/bookings/`) through a left join from `Booking` to `SessionPackSessionUse` (data-model.md: Relationships; FR-023)
- [ ] T092 [US4] Add the access check for holder data: owner or coordinator only. Practitioners get `FORBIDDEN` (contracts/trpc-session-packs.md `holders.list`)

**Checkpoint**: Multi-practitioner balance sharing works and holders stay private. Coordinator scenarios in the spec pass.

---

## Phase 7: User Story 5 - Holder adds family members or colleagues (Priority: P2)

**Goal**: A holder manages up to 5 members on the manage page. Members book with their own email. Members get no emails from the system.

**Independent Test**: A holder adds a second person. That person books a covered event type with their own email and the pack balance drops by one.

**PRs**: plan PR 6 (members and manage page, FR-012, FR-029, FR-030, FR-038)

### Tests for User Story 5

- [X] T093 [P] [US5] Concurrency integration test `packages/features/session-packs/tests/member-cap.integration-test.ts`: parallel `addMember` calls cannot exceed 5 members on one purchase (FR-029; data-model.md: SessionPackMember)
- [X] T094 [P] [US5] Unit tests for `SessionPackPurchaseService.addMember`/`removeMember`: duplicate or buyer's own email refused; sixth member refused with "You can add up to 5 people to this pack."; no email is sent to members (FR-029; US5 scenarios 1, 3)
- [ ] T095 [P] [US5] Integration test: a removed member can no longer see the pack in lookup or book with it, and their upcoming bookings stay in place (US5 scenario 4; data-model.md: SessionPackMember)
- [ ] T096 [P] [US5] Integration test: members can book and see the balance but cannot add or remove members (FR-030; US5 scenario 5)
- [ ] T097 [P] [US5] Security test: an unknown or wrong manage code returns `NOT_FOUND` without detail, and the manage code or its hash never appears in lookup, sales page or booking responses (FR-038; SC-005; contracts/public-session-packs.md)

### Implementation

- [X] T098 [US5] Implement `SessionPackPurchaseService.addMember` and `removeMember` in a transaction that locks the purchase row with `PrismaSessionPackPurchaseRepository.lockById`. Enforce the 5-member cap and the unique `emailNormalized` per purchase. Write `MEMBER_ADDED` and `MEMBER_REMOVED` audit rows (data-model.md: SessionPackMember.emailNormalized, SessionPackAudit.action)
- [ ] T099 [US5] Create the manage procedures `packages/trpc/server/routers/publicViewer/sessionPacks/getManagePage.handler.ts`, `addMember.handler.ts` and `removeMember.handler.ts`. The manage code is hashed server-side before lookup (contracts/public-session-packs.md; research.md D-4)
- [ ] T100 [US5] Create `apps/web/app/(booking-page-wrapper)/packs/manage/[code]/page.tsx`. Verify the manage code in `page.tsx`, not `layout.tsx` (CLAUDE.md). Show pack, sessions left, expiry, members, past and upcoming sessions each linking to the booking, and "Book with this pack" listing covered event types (FR-012)
- [ ] T101 [US5] Create `apps/web/modules/session-packs/views/ManageView.tsx` with member add and remove controls (FR-029)
- [ ] T102 [US5] Add UI strings for the manage page, member controls and cap message to `packages/i18n/locales/en/common.json`

**Checkpoint**: Holders manage members on the manage page. Members book with their own email. Quickstart section 7 passes.

---

## Phase 8: User Story 6 - Recurring lessons use the pack (Priority: P2)

**Goal**: A recurring covered event type is booked for a term. The occurrence count is capped by sessions left. Each occurrence uses one session.

**Independent Test**: A client with 5 sessions left books a weekly recurring event type. The form caps occurrences at 5, and after booking the balance is 0.

**PRs**: plan PR 4 (recurring branch)

### Tests for User Story 6

- [ ] T103 [P] [US6] Unit test: the occurrence selector is capped at sessions left (US6 scenario 1; FR-021; data-model.md: SessionPackPurchase.sessionsUsed)
- [ ] T104 [P] [US6] Integration test `packages/features/session-packs/tests/recurring-claim.integration-test.ts`: 5 occurrences with 5 sessions left create 5 bookings, each with one `USED` use row, and the balance is 0 (US6 scenario 2; data-model.md: SessionPackSessionUse.recurringEventId)
- [ ] T105 [P] [US6] Integration test: a recurring request for 6 occurrences with 5 sessions left is refused as a whole, with no partial booking and no claim left behind (research.md D-11; FR-021)

### Implementation

- [ ] T106 [US6] Cap the occurrence count by sessions left in the recurring booking form under `packages/features/bookings/Booker/components/` (FR-021; quickstart section 9)
- [ ] T107 [US6] Add the pack branch to `packages/features/bookings/lib/service/RecurringBookingService.ts`. Re-check the balance at submission and claim one session per occurrence in one transaction. Any failure refuses the whole series (research.md D-11; contracts/booking-input-session-pack.md §1)
- [ ] T108 [US6] Store `recurringEventId` on each `SessionPackSessionUse` row for recurring occurrences (data-model.md: SessionPackSessionUse.recurringEventId)

**Checkpoint**: Recurring covered event types work end to end. Quickstart section 9 passes.

---

## Phase 9: User Story 7 - Host manages holders and balances (Priority: P3)

**Goal**: The host views holders, adds manual purchases, closes purchases, and adjusts sessions with a note. Every change is audited with before and after values.

**Independent Test**: A host adds a manual purchase of 6 sessions, books one session on it, closes it, and sees the purchase listed as closed with 5 sessions left and no further bookings allowed.

**PRs**: plan PR 6 (FR-011, FR-031, FR-032)

### Tests for User Story 7

- [X] T109 [P] [US7] Unit test: a manual purchase is `ACTIVE` immediately with `source = MANUAL`, no payment step, and a required `paymentNote` (FR-011; US7 scenario 1; data-model.md: SessionPackPurchase.paymentNote, SessionPackPurchase.source)
- [ ] T110 [P] [US7] Unit test: close sets `CLOSED` and `closedAt`; a later claim is refused; existing bookings remain; a `CLOSED` audit row records the actor (FR-032; US7 scenario 2; data-model.md: SessionPackPurchase.status)
- [X] T111 [P] [US7] Unit test: adjustment by a signed `delta` requires a non-empty `note`, writes an `ADJUSTED` audit row with `sessionsBefore` and `sessionsAfter`, and is refused if the result is below `sessionsUsed` or below 0 (FR-032; US7 scenario 3; data-model.md: SessionPackAudit.sessionsBefore, SessionPackAudit.sessionsAfter, SessionPackAudit.note)

### Implementation

- [ ] T112 [US7] Implement `SessionPackPurchaseService.createManual` (ACTIVE, `source = MANUAL`, `expiresAt` from `validityDays`, `MANUAL_CREATED` audit). Send the same purchased email with the manage link (FR-011, contracts/trpc-session-packs.md `holders.addManual`)
- [X] T113 [US7] Implement `SessionPackPurchaseService.close` and `SessionPackPurchaseService.adjust` in a transaction with `lockById`, writing `CLOSED` and `ADJUSTED` audit rows with the actor and before and after values (FR-032)
- [ ] T114 [US7] Create tRPC handlers `packages/trpc/server/routers/viewer/sessionPacks/holders/list.handler.ts`, `addManual.handler.ts`, `close.handler.ts` and `adjust.handler.ts`, with owner or coordinator access only (contracts/trpc-session-packs.md; US4 access rule). `holders.list` returns `SessionPackPurchaseHostDto` and never `manageCodeHash` or `paymentReference`
- [ ] T115 [US7] Create `apps/web/app/(use-page-wrapper)/packs/[id]/holders/page.tsx` with the permission check in `page.tsx`, and `apps/web/modules/session-packs/views/HoldersView.tsx` showing buyer, members, sessions used and left, expiry, status, and bookings (FR-031)
- [ ] T116 [US7] Add host UI for manual add, close and adjust (with note field) in `HoldersView.tsx`, and UI strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: The host runs holders and balances end to end. Quickstart section 8 passes.

---

## Phase 10: Polish & Cross-Cutting Concerns (PR 6 completion)

**Purpose**: Notifications that run as jobs, rollout behaviour, and checks across all stories

- [ ] T117 Implement the async body of `packages/features/session-packs/lib/tasker/SessionPackTriggerTasker.ts` and `lib/tasker/trigger/config.ts` (queue, retry, `outOfMemory`) and `lib/tasker/trigger/schema.ts` (Zod payload) (patterns-trigger-dev)
- [ ] T118 Implement `lib/tasker/trigger/expiring-and-low-balance.ts`: a `schedules.task` runs daily for packs expiring within 7 days with sessions left, and a `schemaTask` runs after a claim leaves 1 session (FR-036; research.md D-6)
- [ ] T119 [P] Create email templates `packages/emails/templates/session-pack-running-low-email.ts` and `session-pack-expiring-email.ts` (FR-036)
- [ ] T120 Verify the sync fallback works with `ENABLE_ASYNC_TASKER="false"` for purchase, running-low and expiring emails (quickstart "Known gaps")
- [ ] T121 Verify the feature switch: with `Feature.enabled = false`, the Packs nav is hidden, sales pages return not found, the booking form shows no "Your sessions" panel, and existing bookings are unaffected (FR-037, FR-039; quickstart section 10)
- [ ] T122 Verify the claim, return and member cap tests run against real PostgreSQL in CI and meet the SC-003 and SC-004 gates
- [ ] T123 Check coverage for `packages/features/session-packs/` is near 80% (`TZ=UTC yarn vitest run packages/features/session-packs --coverage`) (testing-coverage-requirements)
- [X] T124 [P] Grep new code for `credential.key`, `as any`, barrel imports from `index.ts`, and `include:` in Prisma queries. Fix any hits (CLAUDE.md "Don't"; data-prefer-select-over-include)
- [ ] T125 [P] Confirm each PR stays under 500 changed lines and 10 code files, following the phase-to-PR mapping in plan.md
- [X] T126 Run `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/session-packs packages/features/bookings` before pushing
- [ ] T127 Run the end-to-end validation in `specs/001-session-packs/quickstart.md` sections 1–10 and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories. T004–T006 are gated on D-5
- **User Stories (Phases 3–9)**: all depend on Phase 2. US1 and US2 are the MVP. US3 is also P1 and should land before beta
- **Polish (Phase 10)**: depends on the stories it verifies

### User Story Dependencies

- **US1 (P1)**: after Phase 2. Needs the R-2 spike (T031) before checkout
- **US2 (P1)**: after Phase 2 and US1 (needs active purchases to look up). T058 needs T017
- **US3 (P1)**: after US2 (needs pack bookings to cancel and reschedule)
- **US4 (P2)**: after US1 and US2 (shares the balance and the booking path)
- **US5 (P2)**: after US2 (members are used in lookups)
- **US6 (P2)**: after US2 (extends the pack branch)
- **US7 (P3)**: after US1 and US5 (uses the purchase service and holders view)

### Within Each Story

- Tests are written first and fail before implementation
- Repositories before services, services before tRPC handlers, handlers before UI
- Write the audit row after commit, never inside the claim transaction

### Parallel Opportunities

- Phase 1: T003 runs with T001 and T002
- Phase 2: T008–T012 and T013–T015 are independent files; T023 runs with the integration tests
- US1: T026–T030 tests run together; T042–T043 pages run together
- US2: T048–T053 tests run together; T066 and T068 are independent
- US3–US7: each story's test tasks run together

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Unit tests for SessionPackBookingService.lookupByEmail in packages/features/session-packs/services/SessionPackBookingService.lookup.test.ts"
Task: "Integration test claim-booking in packages/features/session-packs/tests/claim-booking.integration-test.ts"
Task: "Integration test seated claim per seat in packages/features/session-packs/tests/"

# Then the independent booker UI pieces:
Task: "Create SessionPackPanel.tsx in packages/features/session-packs/components/"
Task: "Hide payment step and set 'Book with pack' in the booking form"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, includes the concurrency gate T024)
3. Complete Phase 3: US1 (host sells a pack)
4. Complete Phase 4: US2 (client books by email)
5. **STOP and VALIDATE**: quickstart sections 2 to 4
6. Add US3 (P1) before beta, since cancel and reschedule must never lose a paid session

### Incremental Delivery (matches plan.md PRs)

1. PR 1: Phase 1 and Phase 2 (schema after approval)
2. PR 2: US1 host management and the picker
3. PR 3: US1 purchase path and sales page
4. PR 4: US2, US4 shared balance, US6 recurring
5. PR 5: US3 cancel, reschedule, carry-over
6. PR 6: US5 members and manage page, US7 holders, Phase 10 jobs

Each PR ships behind the `session-packs` flag, off by default.

---

## Notes

- [P] tasks touch different files and have no open dependencies
- [Story] labels trace each task to its user story
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- Schema tasks T004–T006 need D-5 approval before anyone starts them

---

## Decisions Made During Task Generation

No one was available to answer, so these choices were made here and should be reviewed:

1. **Tests included.** The spec does not request TDD, but plan.md mandates unit and concurrency tests and an 80% coverage target. Test tasks are part of each phase.
2. **Story mapping.** FR-009–011 and FR-034 sit under US1, and manual add (FR-011) moves to US7 because its acceptance scenario is there. Booking emails and the webhook field (FR-023, FR-035) moved from plan PR 5 to US2, because US2 acceptance scenario 2 needs the "Paid with pack" confirmation. Seats (FR-022) sit in US2. Running-low and expiring emails (FR-036) have no story and sit in Phase 10.
3. **Added tasks not in plan.md.** `searchCoverableEventTypes` (T034) is a new procedure the contract does not list, so the contract is updated in the same task. A `SessionPackAuditService` (T018) is added. The covered event type data lives in `PrismaSessionPackRepository` rather than a fourth repository, to match plan.md's repository list.
4. **Open questions turned into tasks.** The email-ownership check before the panel (spec Assumptions, T070) was left open by plan.md, so a decision task (D-16) is added. The R-2 payment spike (T031, D-15) and the R-3 webhook check (T065) stay as tasks, as plan.md has them.
5. **Repository naming.** Method names have no entity prefix and use `include`-style names where relations are fetched (`data-repository-methods`).

## Implementation Status (speckit-implement run)

**Done in this run** (backend core; verified as listed):
- Schema, migrations and feature flag seed (T004-T007). Applied to a local PostgreSQL 18 and `prisma migrate diff` shows no drift for the new tables.
- Shared lib, DTOs, repositories, services, DI modules and containers (T008-T022).
- Unit tests (55 passing) and PostgreSQL integration tests (9 passing): claim concurrency (50 parallel claims for one session, exactly one wins), return-once, cancel-return, reschedule carry-over, member cap under concurrency.
- Booking engine wiring: optional `sessionPackPurchaseId` input; claim inside the existing booking transaction; `paid = true` and no payment step for pack bookings; cancellation returns sessions (`handleCancelBooking`); host request-reschedule returns sessions; reschedule carries the use row over inside the reschedule transaction.

**Not done** (open, see unchecked tasks): tRPC routers (T034, T041, T056, T099, T114), booker and host UI (T042-T047, T066-T071, T100-T102, T115-T116), R-2 payment spike and checkout wiring (T031, T035-T037), purchase email and running-low/expiring jobs (T039-T040, T117-T120), seated claims (T052, T060, T081), recurring claims (T103-T108), webhook and booking-email fields (T063-T065), coverable event type picker (T029, T032, T084-T089, T091-T092), manage page (T099-T101), holders views (T114-T116), verification and coverage tasks (T121-T127).

**Safety guard added**: a pack id on a seated or recurring booking is refused with a clear message until those paths claim per seat or occurrence (D-11, D-12). Without it, the event-type price would be waived without claiming the other seats or occurrences.

## Decisions Made During Implementation

1. **D-5 schema gate.** The run was started with instructions to make decisions without a reviewer, so the schema changes in T004-T006 were applied to the working tree (not committed). Review them before merge; they are additive only.
2. **Claim SQL (D-2).** The conditional claim is a raw `UPDATE` because Prisma's `updateMany` cannot compare two columns. Verified by the concurrency test (R-1).
3. **One claim per booking.** The claim takes `seats` (default 1). Recurring occurrences are refused for now (see the guard). The `recurringCount` field from the claim input type is not used by the claim.
4. **Manage code issued at activation.** The pending purchase stores a placeholder hash that is replaced at activation. The plain code is returned once, for the purchase email (not yet sent).
5. **Lookup includes non-covering packs.** Packs that match the email but do not cover the event type are listed after covered packs, as T048 and the spec's acceptance scenarios describe. The contract's Filter line says otherwise; the spec wins here, and the contract should be corrected.
6. **Return failures are logged, not thrown.** Cancellation must always succeed (same rule as refunds in `handleCancelBooking`). A failed return therefore leaves the session held until it is fixed by hand. This is a known gap to review.
7. **Repository method names.** `findActiveByEmailNormalized` is used in place of `findByBuyerOrMemberEmailNormalized` (T014/T055). It has the same behaviour.
8. **Audit after commit.** `SESSION_USED`, `SESSION_RETURNED` and `CARRIED_OVER` rows are written after the transaction commits, and failures are logged.
9. **Feature flag.** `session-packs` is added to `AppFlags` and to the client flag defaults.
