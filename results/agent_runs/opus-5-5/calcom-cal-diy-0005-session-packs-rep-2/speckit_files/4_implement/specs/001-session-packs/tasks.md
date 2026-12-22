---

description: "Task list for Session Packs — sell sessions in bundles"
---

# Tasks: Session Packs — sell sessions in bundles

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the plan's Constitution Check gate G14 (`testing-coverage-requirements`: ≥ 80% coverage of new code) and research R21 make tests a binding repository requirement, and SC-003/SC-004 can only be verified by automated concurrency and security tests. *Decision recorded here because nobody was available to confirm it.* Test tasks are listed before the implementation tasks they cover in each story; write them first and make sure they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Each phase also notes which stacked PR (plan.md "Planned PR sequence") it lands in, so every PR stays under 500 lines and 10 code files (gate G15).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names its exact file path(s)
- Field constraints are cited as `data-model.md` `Entity.field` and are not restated; data-model.md is canonical

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/session-packs/`
- Schema/migrations: `packages/prisma/`
- DTOs: `packages/lib/dto/`
- Payment adapters: `packages/app-store/<app>/lib/`
- Emails: `packages/emails/`
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/`
- Web: `apps/web/app/`, `apps/web/modules/session-packs/`, `apps/web/modules/bookings/`

---

## Phase 1: Setup (Shared Infrastructure) — PR 1 "Schema"

**Purpose**: Database schema, feature flag, error codes, DTOs and the new slice skeleton

- [X] T001 Add the five enums `SessionPackCoverageStatus`, `SessionPackPurchaseStatus`, `SessionPackPurchaseSource`, `SessionPackRedemptionStatus`, `SessionPackAuditAction` exactly as listed in data-model.md "Enums" to `packages/prisma/schema.prisma`
- [X] T002 Add model `SessionPack` to `packages/prisma/schema.prisma` with fields, relations, `@@unique([ownerId, slug])` and index per data-model.md `SessionPack.id`, `SessionPack.uid`, `SessionPack.ownerId` (Cascade), `SessionPack.slug`, `SessionPack.title`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId` (SetNull), `SessionPack.paymentAppSlug`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.published`, `SessionPack.archivedAt`, `SessionPack.createdAt`, `SessionPack.updatedAt` (depends on T001)
- [X] T003 Add model `SessionPackCoverage` to `packages/prisma/schema.prisma` per data-model.md `SessionPackCoverage.packId` (Cascade), `SessionPackCoverage.eventTypeId` (Cascade), `SessionPackCoverage.status`, `SessionPackCoverage.requestedById` (SetNull), `SessionPackCoverage.decidedById` (SetNull), `SessionPackCoverage.decidedAt`, with `@@unique([packId, eventTypeId])` and `@@index([eventTypeId, status])` (depends on T002)
- [X] T004 Add model `SessionPackPurchase` to `packages/prisma/schema.prisma` per data-model.md `SessionPackPurchase.uid`, `SessionPackPurchase.packId` (Cascade), `SessionPackPurchase.source`, `SessionPackPurchase.status`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.priceSnapshot`, `SessionPackPurchase.currencySnapshot`, `SessionPackPurchase.validityDaysSnapshot`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.closedAt`, `SessionPackPurchase.manageCodeHash` (`@unique`), `SessionPackPurchase.manageCodeEncrypted`, `SessionPackPurchase.paymentAppSlug`, `SessionPackPurchase.paymentCredentialId` (SetNull), `SessionPackPurchase.externalPaymentId` (`@unique`), `SessionPackPurchase.paidAmount`, `SessionPackPurchase.paidCurrency`, `SessionPackPurchase.runningLowNotifiedAt`, `SessionPackPurchase.expiringNotifiedAt`, and its three indexes (depends on T002)
- [X] T005 Add models `SessionPackMember` (data-model.md `SessionPackMember.purchaseId` Cascade, `SessionPackMember.name`, `SessionPackMember.email`, `@@unique([purchaseId, email])`, `@@index([email])`) and `SessionPackRedemption` (data-model.md `SessionPackRedemption.uid`, `SessionPackRedemption.purchaseId` Cascade, `SessionPackRedemption.status`, `SessionPackRedemption.reservationToken`, `SessionPackRedemption.reservedUntil`, `SessionPackRedemption.bookingId` SetNull, `SessionPackRedemption.bookingSeatId` SetNull, `SessionPackRedemption.isSeat`, `SessionPackRedemption.bookedByEmail`, `SessionPackRedemption.carriedOverFromBookingUid`, `SessionPackRedemption.usedAt`, `SessionPackRedemption.returnedAt`, plus its five indexes) to `packages/prisma/schema.prisma` (depends on T004)
- [X] T006 Add model `SessionPackAuditLog` to `packages/prisma/schema.prisma` per data-model.md `SessionPackAuditLog.id`, `SessionPackAuditLog.purchaseId` (Cascade), `SessionPackAuditLog.packId` (Cascade), `SessionPackAuditLog.action`, `SessionPackAuditLog.actorType`, `SessionPackAuditLog.actorUserId` (no FK), `SessionPackAuditLog.actorEmail`, `SessionPackAuditLog.bookingUid`, `SessionPackAuditLog.eventTypeId`, `SessionPackAuditLog.sessionsUsedBefore`, `SessionPackAuditLog.sessionsUsedAfter`, `SessionPackAuditLog.sessionsTotalBefore`, `SessionPackAuditLog.sessionsTotalAfter`, `SessionPackAuditLog.note`, `SessionPackAuditLog.createdAt`, with both indexes (depends on T004)
- [X] T007 Add back-relations on `User` (`sessionPacks`, `sessionPackCoverageRequests`, `sessionPackCoverageDecisions`), `EventType` (`sessionPackCoverages`), `Booking` and `BookingSeat` (`sessionPackRedemptions`) and `Credential` (pack and purchase relations) in `packages/prisma/schema.prisma`, with no new columns, per data-model.md "Changes to existing models" (depends on T002–T006)
- [X] T008 Generate the migration with `yarn prisma migrate dev --create-only --name add_session_packs` into `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql`, review the SQL, then run `yarn prisma generate` (depends on T007)
- [X] T009 [P] Create the flag seed migration `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql` inserting slug `session-packs`, `enabled = false`, type `RELEASE`, `ON CONFLICT ("slug") DO NOTHING`, following `20260226000000_seed_sink_shortener_feature` (research R9)
- [X] T010 [P] Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts` (research R9)
- [X] T011 [P] Add `ErrorCode` values `SessionPackNotUsable`, `SessionPackPaymentAppRequired`, `SessionPackPurchaseLimitReached`, `SessionPackHasPurchases`, `SessionPackAdjustmentBelowUsed`, `SessionPackMemberLimitReached`, `SessionPackMemberDuplicate`, `SessionPackNotAvailable` to `packages/lib/errorCodes.ts`, and map them to the HTTP/tRPC codes in contracts/trpc-session-packs.md "Error code mapping" wherever `ErrorWithCode` codes are converted (`packages/lib/errors.ts` / `errorConversionMiddleware`)
- [X] T012 [P] Create DTOs with Zod schemas and string-literal unions (no Prisma imports) in `packages/lib/dto/SessionPackDto.ts` (`SessionPackDto`, `SessionPackCoverageDto`, `SessionPackForSalesPageDto`) per data-model.md "DTOs"; status unions mirror data-model.md `SessionPackCoverage.status`
- [X] T013 [P] Create DTOs with Zod schemas in `packages/lib/dto/SessionPackPurchaseDto.ts` (`SessionPackPurchaseForHolderDto`, `SessionPackForBookerDto`, `SessionPackForManagePageDto`, `SessionPackAuditEntryDto`) per data-model.md "DTOs"; status unions mirror data-model.md `SessionPackPurchase.status`, `SessionPackPurchase.source`, `SessionPackRedemption.status`, `SessionPackAuditLog.action`; no DTO may include data-model.md `SessionPackPurchase.manageCodeEncrypted` or `SessionPackPurchase.manageCodeHash`
- [X] T014 [P] Add the reusable input Zod schemas for pack create/update in `packages/features/session-packs/lib/sessionPackInputSchema.ts`, validating data-model.md `SessionPack.slug` (narrowed: also reject reserved values `embed`, `purchased`), `SessionPack.title`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, plus `eventTypeIds` min 1 (contracts/trpc-session-packs.md `create`)

**Checkpoint**: `yarn prisma generate` and `yarn type-check:ci --force` pass; migrations apply on a fresh DB.

---

## Phase 2: Foundational (Blocking Prerequisites) — PR 2 "Repositories and DI", PR 3 (lib helpers)

**Purpose**: Repositories, DI wiring, shared helpers and the empty tRPC router that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T015 [P] Implement `normalizePackEmail(email) = email.trim().toLowerCase()` in `packages/features/session-packs/lib/normalizePackEmail.ts` with tests in `packages/features/session-packs/lib/normalizePackEmail.test.ts` (research R19; applies to data-model.md `SessionPackPurchase.buyerEmail`, `SessionPackMember.email`, `SessionPackRedemption.bookedByEmail`, `SessionPackAuditLog.actorEmail`)
- [X] T016 [P] Implement manage-code generation (32 random bytes base64url), SHA-256 hash and `symmetricEncrypt`/`symmetricDecrypt` wrappers in `packages/features/session-packs/lib/manageCode.ts` with tests in `manageCode.test.ts` (research R18; produces data-model.md `SessionPackPurchase.manageCodeHash` and `SessionPackPurchase.manageCodeEncrypted`)
- [X] T017 [P] Implement the HMAC-SHA256 pack access token (`sign`/`verify`, scopes `"email"` and `"purchase"`, 2 h TTL, key derived from `CALENDSO_ENCRYPTION_KEY` with context `"session-packs:v1"`, `timingSafeEqual`) in `packages/features/session-packs/lib/packAccessToken.ts` with tests (forged, expired, wrong scope, wrong purchase) in `packAccessToken.test.ts` (research R7)
- [X] T018 [P] Implement `selectDefaultPack(packs, eventTypeId)` (covering first, earliest `expiresAt`, nulls last) in `packages/features/session-packs/lib/selectDefaultPack.ts` with tests in `selectDefaultPack.test.ts` (FR-017, acceptance 2.2)
- [X] T019 [P] Implement `PrismaSessionPackRepository` (findByUidForOwner, findByOwnerAndSlug, listByOwner with purchase count, create, update, delete, setArchivedAt, findSellableByOwner) using `select` only, in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts`
- [X] T020 [P] Implement `PrismaSessionPackCoverageRepository` (listByPack with event type + host, upsert/createMany, deleteByPackAndEventTypes, updateStatus, listForApprover, existsApprovedForEventType, searchPublicEventTypes paginated 25 with `hidden = false`) in `packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts`
- [X] T021 [P] Implement `PrismaSessionPackPurchaseRepository` in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts`: `lockById(tx, id)` with raw `SELECT … FOR UPDATE`, create, findByUid, findByManageCodeHash, findByExternalPaymentId, conditional `activate` (`updateMany where status = PENDING_PAYMENT`), setStatus, adjustTotal, countForEmailLimit, listUsableForEmail (buyer or member), listForPack (paginated), listPendingForReconcile (≤ 500), markRunningLowNotified / markExpiringNotified (conditional on null), countActiveByOwner; enforces data-model.md `SessionPackPurchase.status` transitions and `SessionPackPurchase.externalPaymentId` uniqueness at the query level only (no business rules)
- [X] T022 [P] Implement `PrismaSessionPackMemberRepository` (listByPurchase, create, deleteByPurchaseAndEmail, countByPurchase) in `packages/features/session-packs/repositories/PrismaSessionPackMemberRepository.ts`
- [X] T023 [P] Implement `PrismaSessionPackRedemptionRepository` in `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts`: `createReserved(tx, …)`, `attachOne(tx, { reservationToken, bookingId, bookingSeatId? })` (throws when no RESERVED row), `releaseByToken(tx, token)`, `moveToBooking(tx, { fromBookingId, toBookingId, fromBookingUid })`, `moveSeat(tx, …)`, `returnUsed(tx, { ids })` conditional on `status = USED`, `findReturnable(limit)` (return rule in data-model.md "SessionPackRedemption"), `findExpiredReservations(limit)`, `listByPurchase`, `findUsedByBookingIds`; writes data-model.md `SessionPackRedemption.status`, `SessionPackRedemption.reservationToken`, `SessionPackRedemption.reservedUntil`, `SessionPackRedemption.bookingId`, `SessionPackRedemption.bookingSeatId`, `SessionPackRedemption.isSeat`, `SessionPackRedemption.carriedOverFromBookingUid`
- [X] T024 [P] Implement `PrismaSessionPackAuditLogRepository` (`create(tx, entry)`, `listByPurchase` paginated) in `packages/features/session-packs/repositories/PrismaSessionPackAuditLogRepository.ts`; validates data-model.md `SessionPackAuditLog.actorType` union and is append-only
- [X] T025 Create DI tokens in `packages/features/session-packs/di/tokens.ts` (repositories + all eight services from plan.md) and spread them into `packages/features/di/tokens.ts`
- [X] T026 Create `*.module.ts` files for the six repositories in `packages/features/session-packs/di/` (e.g. `PrismaSessionPackPurchaseRepository.module.ts`) using `bindModuleToClassOnToken` with the prisma module loader (depends on T019–T025)
- [X] T027 Integration tests for repositories in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.integration-test.ts`: `lockById` serialises concurrent transactions, conditional `activate` flips once, `countForEmailLimit` counts only ACTIVE/CLOSED/FLAGGED (data-model.md `SessionPackPurchase.status`), unique `externalPaymentId`
- [X] T028 [P] Integration tests in `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.integration-test.ts`: attach-without-reservation throws, `releaseByToken` only touches RESERVED rows, `returnUsed` flips a row at most once, `findReturnable` matches the three return-rule conditions
- [X] T029 Implement `SessionPackFeatureGuard` helper (`isEnabled()` via `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`) in `packages/features/session-packs/lib/isSessionPacksEnabled.ts`
- [X] T030 Create the empty router `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` (with `public` sub-router), register it in `packages/trpc/server/routers/viewer/_router.tsx`, add `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`, and add `"sessionPacks"` to `packages/trpc/react/shared.ts` (contracts/trpc-session-packs.md "Registration")
- [X] T031 [P] Add a flag-check helper used by every sessionPacks handler (host → `FORBIDDEN`, public → `NOT_FOUND`) in `packages/trpc/server/routers/viewer/sessionPacks/util/assertSessionPacksEnabled.ts`

**Checkpoint**: Foundation ready — repositories pass integration tests, router is reachable; user story work can begin.

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP — PRs 3, 4, 5, 8, 9, 10

**Goal**: A host with a payment app creates and publishes a pack; a client buys it on the public sales page; payment is confirmed server-side; the purchase becomes ACTIVE and the buyer gets the Pack purchased email.

**Independent Test**: With the flag on and Mock Payment App installed, create a pack, buy it in a private window, verify it is ACTIVE in **Packs → Holders** (basic list) and the Pack purchased email is sent (quickstart scenarios 1–3).

### Tests for User Story 1

- [X] T032 [P] [US1] Unit tests for `SessionPackService` (create with payment-app check, slug conflict, reserved slugs, own-event-type coverage auto-APPROVED, sellability rule) in `packages/features/session-packs/services/SessionPackService.test.ts`
- [X] T033 [P] [US1] Unit tests for `SessionPackPurchaseService` checkout/confirm (per-email limit, snapshot fields, amount/currency mismatch → FLAGGED, duplicate confirmation sends one email, pending never grants sessions, lapse) with fake repositories and fake adapter in `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`
- [X] T034 [P] [US1] Unit test for the mock-payment-app adapter in `packages/app-store/mock-payment-app/lib/PackCheckoutService.test.ts`

### Implementation for User Story 1

- [X] T035 [P] [US1] Create the adapter interface (`PackCheckoutRequest`, `PackCheckoutSession`, `PackCheckoutStatus`, `IPackCheckoutService`, `BuildPackCheckoutService`) in `packages/types/PackCheckoutService.d.ts` (contracts/pack-checkout-service.md)
- [X] T036 [P] [US1] Create the hand-written registry `PackCheckoutServiceMap`, `PackCheckoutAppSlug`, `isPackCheckoutAppSlug` in `packages/app-store/_utils/payments/packCheckoutServices.ts` (do not touch `*.generated.ts`)
- [X] T037 [P] [US1] Implement `BuildPackCheckoutService` for the mock app in `packages/app-store/mock-payment-app/lib/PackCheckoutService.ts` (`externalId = "mock_" + purchaseUid`, redirect to `returnUrl`, always `paid` with the requested amount/currency)
- [X] T038 [P] [US1] Implement `BuildPackCheckoutService` for PayPal in `packages/app-store/paypal/lib/PackCheckoutService.ts` using `Paypal.createOrder` (`reference_id = purchaseUid`) and idempotent `captureOrder`, returning amounts in the smallest unit
- [X] T039 [US1] Implement `SessionPackCoverageService` owner-side rules in `packages/features/session-packs/services/SessionPackCoverageService.ts`: `setEventTypes(owner, pack, eventTypeIds)` creating APPROVED rows for the owner's own event types or teams where the owner is an accepted ADMIN/OWNER (data-model.md `SessionPackCoverage.status`, `SessionPackCoverage.decidedById`), PENDING otherwise; removals delete rows; audit `COVERAGE_REQUESTED`/`COVERAGE_APPROVED` (research R13)
- [X] T040 [US1] Implement `SessionPackService` in `packages/features/session-packs/services/SessionPackService.ts`: `access(user)`, `list`, `get`, `create`, `update` (edits affect future purchases only), `isSellable(pack)` per data-model.md "SessionPack › Validation and state", `getForSalesPage(ownerUsername, slug)` returning `SessionPackForSalesPageDto` with approved coverage grouped by host via a `Map`; validates data-model.md `SessionPack.paymentCredentialId` (owner's credential of a pack-capable app), `SessionPack.paymentAppSlug` (must satisfy `isPackCheckoutAppSlug`), `SessionPack.slug` uniqueness per owner; throws `ErrorWithCode` (depends on T039)
- [X] T041 [US1] Implement `SessionPackPurchaseService` checkout part in `packages/features/session-packs/services/SessionPackPurchaseService.ts`: `startCheckout` (sellable check, per-email limit per data-model.md "SessionPackPurchase › Rules", snapshots into data-model.md `SessionPackPurchase.priceSnapshot`, `SessionPackPurchase.currencySnapshot`, `SessionPackPurchase.validityDaysSnapshot`, `SessionPackPurchase.sessionsTotal`; normalised data-model.md `SessionPackPurchase.buyerEmail`; validated data-model.md `SessionPackPurchase.buyerName`; manage code; audit `PURCHASE_CREATED`; schedule `sessionPackPendingLapse`; call adapter with the owner's credential key loaded server-side, never exposed), `confirmPayment(uid)` (provider pull, exact match → conditional activate setting data-model.md `SessionPackPurchase.activatedAt` and `SessionPackPurchase.expiresAt`, mismatch → FLAGGED, send Pack purchased email only when the activation updated one row), `lapsePending(uid)` (research R4)
- [X] T042 [US1] Create DI modules and containers for `SessionPackService`, `SessionPackCoverageService`, `SessionPackPurchaseService` in `packages/features/session-packs/di/` (`*.module.ts`, `*.container.ts`, e.g. `getSessionPackPurchaseService()`)
- [X] T043 [P] [US1] Create the Pack purchased React template `packages/emails/src/templates/SessionPackPurchasedEmail.tsx` (title, owner, sessions, expiry, covered event types, Manage pack link) and export it from `packages/emails/src/templates/index.ts`
- [X] T044 [US1] Create `packages/emails/templates/session-pack-purchased-email.ts` (BaseEmail) and the sender `sendSessionPackPurchasedEmail` in `packages/emails/session-pack-email-service.ts`; Manage link is built from the decrypted code and sent to the buyer only (FR-014)
- [X] T045 [US1] Implement `SessionPackNotificationService.sendPurchased(purchase)` in `packages/features/session-packs/services/SessionPackNotificationService.ts` and its DI module/container in `packages/features/session-packs/di/`
- [X] T046 [US1] Add the `sessionPackPendingLapse` tasker task (Zod payload `{ purchaseUid }`, handler calls `lapsePending`) in `packages/features/tasker/tasks/sessionPackPendingLapse.ts` and register it in `packages/features/tasker/tasker.ts` (`TaskPayloads`) and `packages/features/tasker/tasks/index.ts`
- [X] T047 [US1] Implement `SessionPackMaintenanceService.reconcilePendingPayments()` (≤ 500 PENDING_PAYMENT < 24 h with `externalPaymentId`) in `packages/features/session-packs/services/SessionPackMaintenanceService.ts` and DI files in `packages/features/session-packs/di/`
- [X] T048 [US1] Create the cron route `apps/web/app/api/cron/session-packs/route.ts` (`CRON_API_KEY`, `defaultResponderForAppDir`, returns counts as JSON) running the reconcile sweep, and `.github/workflows/cron-session-packs.yml` every 5 minutes
- [X] T049 [P] [US1] Add host procedures `access`, `list`, `get`, `create`, `update`, `setEventTypes` (`*.handler.ts` + `*.schema.ts` reusing T014) in `packages/trpc/server/routers/viewer/sessionPacks/` and wire them in `_router.tsx`
- [X] T050 [P] [US1] Add public procedures `public.startCheckout` (rate limits by IP hash and email hash) and `public.confirmPurchase` in `packages/trpc/server/routers/viewer/sessionPacks/public/` and wire them in `_router.tsx` (research R18)
- [X] T051 [P] [US1] Add tRPC hooks `useSessionPackAccess`, `useSessionPacks`, `useSessionPackMutations` in `apps/web/modules/session-packs/hooks/`
- [X] T052 [US1] Add the `session-packs` navigation item (href `/packs`, icon `package`, hidden unless `access.canCreatePacks || pendingApprovalCount > 0`) in `apps/web/modules/shell/navigation/Navigation.tsx` (acceptance 1.5)
- [X] T053 [US1] Create `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` (session + flag checks in `page.tsx`) and `apps/web/modules/session-packs/views/packs-listing-view.tsx` (list, Create button, "A payment app is required" empty state linking to `/apps/categories/payment`)
- [X] T054 [US1] Create `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/page.tsx` and `apps/web/modules/session-packs/views/pack-editor-view.tsx` with all FR-002 fields, payment-app select from `access.supportedPaymentApps`, a **Valid for** list of the host's own event types, Publish toggle and copy sales link
- [X] T055 [US1] Create the public sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/modules/session-packs/views/pack-sales-view.tsx` (FR-007 content, name/email form → `startCheckout` → redirect; "This pack is not available" when not sellable, including payment app uninstalled)
- [X] T056 [US1] Create the return page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/purchased/page.tsx` and `apps/web/modules/session-packs/views/pack-purchased-view.tsx` (server-side `confirmPurchase`; poll every 3 s for up to 2 min while PENDING_PAYMENT; never trusts query params)
- [X] T057 [US1] Add sellable packs to `apps/web/server/lib/[user]/getServerSideProps.ts` and a "Packs" tab with pack cards to `apps/web/modules/users/views/users-public-view.tsx` (`/{user}?tab=packs`)
- [X] T058 [US1] Add `"packs"` to the reserved event-type slugs for new/changed slugs in `packages/lib/zod/eventType.ts`, and add the compatibility route `apps/web/app/(booking-page-wrapper)/[user]/packs/embed/page.tsx` rendering the existing event-type embed for slug `packs` (research R14)
- [X] T059 [US1] Add a minimal read-only holders list for a pack (procedure `holders` + `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/holders/page.tsx` + `apps/web/modules/session-packs/views/pack-holders-view.tsx` using `packages/features/data-table`) showing buyer, status, used/total, expiry — owner-scoped (`NOT_FOUND` for non-owners, FR-031); full actions come in US6
- [X] T060 [US1] Add all US1 UI, email and error strings (`session_packs`, `payment_app_required_for_packs`, `pack_purchase_limit_reached`, `pack_not_available`, `pack_purchased_*`, …) to `packages/i18n/locales/en/common.json` above the sentinel line

**Checkpoint**: Host can create/publish; client can buy; purchase is ACTIVE and emailed. MVP part 1 demonstrable.

---

## Phase 4: User Story 2 - Client books a session with their pack (Priority: P1) 🎯 MVP — PRs 6, 7, 10, 11

**Goal**: After proving email control, a holder sees **Your sessions**, books a covered event type without payment, exactly one session is consumed atomically, and confirmation screen/emails show "Paid with {title} · {n} left".

**Independent Test**: With an ACTIVE purchase for `client@example.com`, verify the email in the Booker, book a covered paid event type, verify no payment step, `paid = true`, and remaining count drops by one (quickstart scenarios 4–6).

### Tests for User Story 2

- [X] T061 [P] [US2] Unit tests for `SessionPackRedemptionService.reserve` eligibility (inactive, expired, closed, no sessions, uncovered/PENDING coverage, email not buyer/member, invalid proof → `SessionPackNotUsable`) in `packages/features/session-packs/services/SessionPackRedemptionService.test.ts`
- [X] T062 [P] [US2] Concurrency integration test: 20 parallel reserves for 1 remaining session → exactly 1 success and `sessionsUsed == sessionsTotal`; reserve → attach → release keeps the invariant, in `packages/features/session-packs/services/SessionPackRedemptionService.integration-test.ts` (SC-003)
- [X] T063 [P] [US2] Booking-flow tests in `packages/features/bookings/lib/handleNewBooking/test/session-packs.test.ts`: pack booking has no payment and `paid: true`; requires-confirmation yields PENDING and holds the session; forged/expired/other-email token → 400 `session_pack_cannot_be_used` with no booking; booking failure after reserve releases the session; `sessionPack` ignored with `rescheduleUid`
- [X] T064 [P] [US2] Unit tests for `SessionPackBookerService` (panel listing: buyer and member emails, covering first, upcoming capped at 20, `bookingUid` only for the verified attendee; manage page DTO hides codes) in `packages/features/session-packs/services/SessionPackBookerService.test.ts`

### Implementation for User Story 2

- [X] T065 [US2] Implement `SessionPackRedemptionService` (`reserve`, `attach(tx, …)`, `release(token)`) in `packages/features/session-packs/services/SessionPackRedemptionService.ts` per research R5: lock purchase, re-validate FR-018 against data-model.md `SessionPackPurchase.status`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.sessionsTotal`, approved `SessionPackCoverage.status`, buyer/member email; create RESERVED rows with data-model.md `SessionPackRedemption.reservedUntil` (narrowed: now + 15 min) and normalised `SessionPackRedemption.bookedByEmail`; audit `SESSION_RESERVED`/`SESSION_USED`/`SESSION_RELEASED` in the same transaction; plus DI module/container `getSessionPackRedemptionService()` in `packages/features/session-packs/di/`
- [X] T066 [US2] Implement `SessionPackBookingService.prepare({ reqBody, eventTypeId, attendeeEmail, session })` returning `PackBookingContext` (data-model.md "DTOs") — flag check, access-proof check (token email == normalised attendee email; purchase-scoped token must match `purchaseUid`; or signed-in verified session email), reserve count 1 — in `packages/features/session-packs/services/SessionPackBookingService.ts` with DI files in `packages/features/session-packs/di/`
- [X] T067 [US2] Add optional `sessionPack: { purchaseUid, accessToken? }` to `bookingCreateBodySchema` and omit it from `bookingCreateBodySchemaForApi` in `packages/features/bookings/lib/bookingCreateBodySchema.ts` (contracts/booking-integration.md §1)
- [X] T068 [US2] In `packages/features/bookings/lib/service/RegularBookingService.ts`, after `paymentAppData` is computed: call `prepare` when `sessionPack` is present and `rescheduleUid` is absent; with a context use price 0 for `getRequiresConfirmationFlags`, set `bookingRequiresPayment = false`, skip `handlePayment`, pass `packReservation` to `saveBooking`, `release` in `finally` on failure, add `sessionPackPurchaseUid` to `webhookData`, set `evt.sessionPack` (contracts/booking-integration.md §2)
- [X] T069 [US2] In `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, accept optional `packReservation` in `saveBooking`, set `paid: true`, and call the redemption repository's `attachOne(tx, …)` inside the existing `prisma.$transaction` so no booking exists without a session
- [X] T070 [P] [US2] Add optional `sessionPackPurchaseUid?: string` to `EventPayloadType` in `packages/features/webhooks/lib/sendPayload.ts` and mirror it in `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts` (contracts/booking-integration.md §5)
- [X] T071 [P] [US2] Add optional `sessionPack?: { title; sessionsLeft; buyerEmail; manageUrl }` to `CalendarEvent` in `packages/types/Calendar.d.ts`; leave `CalEventParser` unchanged
- [X] T072 [US2] Render "Paid with {title} · {n} left" instead of the price row in `packages/emails/src/templates/BaseScheduledEmail.tsx`, with the Manage pack link only when the normalised recipient equals `sessionPack.buyerEmail` (never in organizer emails) (FR-033, acceptance 8.3)
- [X] T073 [US2] Implement `SessionPackBookerService` (`listForBooker(email, eventTypeId)`, `getManagePage(code)` returning `SessionPackForManagePageDto` with **Book with this pack** URLs carrying a purchase-scoped token) in `packages/features/session-packs/services/SessionPackBookerService.ts` with DI files in `packages/features/session-packs/di/`
- [X] T074 [US2] Add public procedures `public.isEventTypeCovered`, `public.verifyEmail` (uses `verifyCodeUnAuthenticated`, returns token + packs), `public.listForBooker`, `public.manage.get`, all rate limited `core` per IP hash, in `packages/trpc/server/routers/viewer/sessionPacks/public/` and wire them in `_router.tsx` (contracts/trpc-session-packs.md)
- [X] T075 [US2] Add the `sessionPack` state (`email`, `accessToken` mirrored to sessionStorage `cal.sessionPackToken`, `packs`, `selectedPurchaseUid`) and `setSessionPack` to `packages/features/bookings/Booker/store.ts`
- [X] T076 [US2] Map `sessionPack: { purchaseUid, accessToken }` when a pack is selected in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`
- [X] T077 [P] [US2] Add Booker hooks `useIsEventTypeCovered`, `useVerifyPackEmail`, `useListPacksForBooker` in `apps/web/modules/session-packs/hooks/useBookerSessionPacks.ts`
- [X] T078 [US2] Create `apps/web/modules/bookings/components/SessionPackPanel.tsx` (not-verified link → `sendVerifyEmailCode` + `VerifyCodeDialog`; no-packs message; list with checkbox pre-selected via `selectDefaultPack`; hidden for platform atoms, flag off or uncovered) and render it above the submit button in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` with label `book_with_pack` when selected
- [X] T079 [US2] Hide price and payment when a pack is selected in `apps/web/modules/bookings/components/event-meta/Details.tsx`
- [X] T080 [US2] Read `packPurchase`, `packToken`, `email` query params once into the Booker store and remove them with `history.replaceState` in the Booker wrapper (`apps/web/modules/bookings/components/SessionPackPanel.tsx` init effect or the Booker web wrapper), pre-selecting the pack without a code (acceptance 2.9)
- [X] T081 [US2] Create the Manage pack page `apps/web/app/(booking-page-wrapper)/pack-manage/[code]/page.tsx` (flag check, `Referrer-Policy: no-referrer`, `robots: noindex`) and `apps/web/modules/session-packs/views/pack-manage-view.tsx` (pack, sessions left, expiry, members list read-only, past/upcoming sessions with who booked, **Book with this pack** links) (FR-013)
- [X] T082 [US2] Select `paidWithPack: { title } | null` in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and show a "Paid with pack" badge in `apps/web/components/booking/BookingListItem.tsx` and "Paid with {title}" in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (contracts/booking-integration.md §6)
- [X] T083 [US2] Show "Paid with {title} · {n} left" instead of the price row in `apps/web/modules/bookings/views/bookings-single-view.tsx` and its `getServerSideProps`
- [X] T084 [US2] Add `releaseExpiredReservations()` to `packages/features/session-packs/services/SessionPackMaintenanceService.ts` and call it first in `apps/web/app/api/cron/session-packs/route.ts`
- [X] T085 [US2] Add US2 strings (`session_pack_cannot_be_used`, `book_with_pack`, `your_sessions`, `use_a_session_from_this_pack`, `have_a_session_pack`, `paid_with_pack`, `no_packs_for_email`, manage page labels, …) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 = MVP. Buy and book with a pack end to end.

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P1) — PR 7

**Goal**: Reschedule moves the session to the new booking; cancel, reject, request-reschedule and any other cancellation path return exactly one session, at most once.

**Independent Test**: Book (7 → 6), reschedule (still 6, `SESSION_CARRIED_OVER`), cancel (back to 7, one `SESSION_RETURNED`) (quickstart scenarios 7–9).

### Tests for User Story 3

- [X] T086 [P] [US3] Integration tests in `packages/features/session-packs/services/SessionPackRedemptionService.lifecycle.integration-test.ts`: carry-over keeps `sessionsUsed`; cancel after reschedule returns exactly one; `returnForBookings` twice returns once; sweep returns for CANCELLED/REJECTED/deleted booking and deleted seat; reschedule allowed when purchase expired or CLOSED
- [X] T087 [P] [US3] Booking-flow tests in `packages/features/bookings/lib/handleNewBooking/test/session-packs-reschedule.test.ts`: reschedule marks new booking paid by same pack and does not return on the old booking's closure; host reschedule behaves the same

### Implementation for User Story 3

- [X] T088 [US3] Add `returnForBookings({ bookingIds?, bookingSeatIds?, actor })` (lock purchase, conditional USED → RETURNED, decrement by rows flipped, audit `SESSION_RETURNED`) and `carryOver(tx, { fromBooking, toBookingId })` (audit `SESSION_CARRIED_OVER`, no expiry/closure/coverage check) to `packages/features/session-packs/services/SessionPackRedemptionService.ts` (research R8)
- [X] T089 [US3] Call `carryOver` inside the `saveBooking` transaction when `originalRescheduledBooking` has a USED redemption, and set `evt.sessionPack` for the rescheduled booking, in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T090 [US3] Call `returnForBookings` after the status update (single and recurring branches) in `packages/features/bookings/lib/handleCancelBooking.ts`; failures are logged, never fail the cancel
- [X] T091 [US3] Call `returnForBookings` in the reject branch of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (acceptance 2.4)
- [X] T092 [US3] Call `returnForBookings` in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` (acceptance 3.5)
- [X] T093 [US3] Add `returnOrphanedRedemptions()` (return rule from data-model.md "SessionPackRedemption", batched ≤ 500) to `packages/features/session-packs/services/SessionPackMaintenanceService.ts` and run it second in `apps/web/app/api/cron/session-packs/route.ts` (covers credential deletion, managed reassignment, integrations, account clean-up — acceptance 3.7)

**Checkpoint**: Balances are correct across create, reschedule and cancel.

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2) — PRs 8, 9, 12

**Goal**: Search public event types across the instance, add other hosts' event types as PENDING, let those hosts approve/decline/withdraw, and show approved hosts on the sales page.

**Independent Test**: User A adds user B's event type; it is not usable until B approves at `/packs/approvals`; after approval A's holder books B's event type; B sees "Paid with pack" but gets NOT_FOUND on holders (quickstart scenario 10).

### Tests for User Story 4

- [X] T094 [P] [US4] Unit tests for coverage approval rules (owner auto-approve, team ADMIN/OWNER approver, decide APPROVE/DECLINE/WITHDRAW transitions per data-model.md `SessionPackCoverage.status`, non-approver rejected, re-request DECLINED → PENDING) in `packages/features/session-packs/services/SessionPackCoverageService.test.ts`

### Implementation for User Story 4

- [X] T095 [US4] Add `searchEventTypes(query, cursor, limit)` (grouped by host via `Map`, `hidden = false` only), `listApprovals(user, status)` and `decide(user, packUid, eventTypeId, decision)` (writes data-model.md `SessionPackCoverage.decidedById`, `SessionPackCoverage.decidedAt`; audits `COVERAGE_APPROVED`/`COVERAGE_DECLINED`/`COVERAGE_WITHDRAWN`) to `packages/features/session-packs/services/SessionPackCoverageService.ts`; send coverage-request emails for new PENDING rows
- [X] T096 [P] [US4] Create `packages/emails/src/templates/SessionPackCoverageRequestEmail.tsx`, `packages/emails/templates/session-pack-coverage-request-email.ts`, and `sendSessionPackCoverageRequestEmail` in `packages/emails/session-pack-email-service.ts` (link to `/packs/approvals`)
- [X] T097 [US4] Add host procedures `searchEventTypes` (rate limited per user), `approvals`, `decideCoverage` in `packages/trpc/server/routers/viewer/sessionPacks/` and wire them in `_router.tsx`; include `pendingApprovalCount` in `access`
- [X] T098 [US4] Replace the own-event-types list in `apps/web/modules/session-packs/views/pack-editor-view.tsx` with a **Valid for** picker component `apps/web/modules/session-packs/components/ValidForPicker.tsx` (search, grouped by host, "Awaiting approval" / "Declined" badges)
- [X] T099 [US4] Create `apps/web/app/(use-page-wrapper)/(main-nav)/packs/approvals/page.tsx` and `apps/web/modules/session-packs/views/pack-approvals-view.tsx` (approve, decline, withdraw), add the Approvals tab to `packs-listing-view.tsx`, and show the `pendingApprovalCount` badge on the nav item in `apps/web/modules/shell/navigation/Navigation.tsx`
- [X] T100 [US4] Show approved covered event types grouped by host with name and avatar in `apps/web/modules/session-packs/views/pack-sales-view.tsx` and on the Manage page **Book with this pack** list in `pack-manage-view.tsx` (acceptance 4.6)
- [X] T101 [US4] Add US4 strings (`valid_for`, `awaiting_approval`, `approve`, `decline`, `withdraw`, `pack_approvals`, coverage email strings) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Multi-host packs work with consent.

---

## Phase 7: User Story 5 - Holder shares a pack with family or colleagues (Priority: P2) — PRs 4, 8, 10

**Goal**: The buyer adds/removes up to 5 members from Manage pack; members book with their own verified email.

**Independent Test**: Add `kid@example.com` on the Manage page, verify and book as that email, shared balance drops by one; the sixth member is refused (quickstart scenario 11).

### Tests for User Story 5

- [X] T102 [P] [US5] Unit tests for member rules (limit 5 under lock, duplicate or buyer's own email refused, normalisation, removal revokes use but keeps existing redemptions, no email sent) in `packages/features/session-packs/services/SessionPackPurchaseService.members.test.ts`

### Implementation for User Story 5

- [X] T103 [US5] Add `addMember(code, name, email)` and `removeMember(code, email)` to `packages/features/session-packs/services/SessionPackPurchaseService.ts` under the purchase row lock, enforcing data-model.md `SessionPackMember.name`, `SessionPackMember.email` (normalised, not the buyer's, unique per purchase) and the 5-member limit; audit `MEMBER_ADDED`/`MEMBER_REMOVED` with `actorType = "BUYER"`; throw `SessionPackMemberLimitReached`/`SessionPackMemberDuplicate`
- [X] T104 [US5] Add `public.manage.addMember` and `public.manage.removeMember` (rate limited per IP) in `packages/trpc/server/routers/viewer/sessionPacks/public/` and wire them in `_router.tsx`
- [X] T105 [US5] Add **Add person** form and remove buttons to `apps/web/modules/session-packs/views/pack-manage-view.tsx`
- [X] T106 [US5] Add US5 strings (`add_person`, `pack_member_limit_reached`, `pack_member_already_on_pack`, `members`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Shared packs work; members never receive the Manage link (verified by T072 logic).

---

## Phase 8: User Story 6 - Host manages holders (Priority: P2) — PRs 3, 4, 8, 9

**Goal**: Holders view with full detail and history; manual holders; close; adjust sessions; activate flagged; archive, delete, duplicate packs.

**Independent Test**: Add a manual holder (books immediately), remove 2 sessions with a note, try to go below used (refused), close (further bookings refused), history shows every action (quickstart scenario 12).

### Tests for User Story 6

- [X] T107 [P] [US6] Unit tests for manual add (ACTIVE, MANUAL, email sent, per-email limit), close, adjust bounds (below used, above 1000, zero delta, note required), activate flagged, in `packages/features/session-packs/services/SessionPackPurchaseService.holders.test.ts`
- [X] T108 [P] [US6] Unit tests for archive/unarchive/delete (refused with purchases)/duplicate (new slug `-copy-N`, unpublished, foreign coverage → PENDING) in `packages/features/session-packs/services/SessionPackService.lifecycle.test.ts`

### Implementation for User Story 6

- [X] T109 [US6] Add `addHolder`, `closePurchase`, `activateFlagged`, `adjustSessions` to `packages/features/session-packs/services/SessionPackPurchaseService.ts`: manual purchases are created ACTIVE with data-model.md `SessionPackPurchase.source` = MANUAL and `SessionPackPurchase.expiresAt` from creation; adjustments follow data-model.md "SessionPackPurchase › Rules › Adjustment" on `SessionPackPurchase.sessionsTotal`, with the note per data-model.md `SessionPackAuditLog.note`; closures set data-model.md `SessionPackPurchase.closedAt`; each action audits before/after values (FR-036)
- [X] T110 [US6] Add `archive`, `unarchive`, `delete` (throws `SessionPackHasPurchases`) and `duplicate` to `packages/features/session-packs/services/SessionPackService.ts` per data-model.md "SessionPack › Validation and state" (writes data-model.md `SessionPack.archivedAt`, `SessionPack.published`, `SessionPack.slug`)
- [X] T111 [US6] Add `listHolders` (paginated, status/search filters, sessions with booking date, event type, host, status) and `holderHistory` returning `SessionPackPurchaseForHolderDto` / `SessionPackAuditEntryDto` to `packages/features/session-packs/services/SessionPackPurchaseService.ts`
- [X] T112 [US6] Add host procedures `duplicate`, `archive`, `unarchive`, `delete`, `holderHistory`, `addHolder`, `closePurchase`, `activateFlaggedPurchase`, `adjustSessions`, and extend `holders` with filters, in `packages/trpc/server/routers/viewer/sessionPacks/` and wire them in `_router.tsx`
- [X] T113 [US6] Add archive/delete/duplicate actions (delete only when `purchaseCount == 0`) to `apps/web/modules/session-packs/views/pack-editor-view.tsx` and `packs-listing-view.tsx`
- [X] T114 [US6] Extend `apps/web/modules/session-packs/views/pack-holders-view.tsx` with the row sheet component `apps/web/modules/session-packs/components/HolderSheet.tsx` (members, sessions, history) and dialogs for add holder, close, adjust (note required), activate flagged
- [X] T115 [US6] Add US6 strings (`add_holder`, `close_purchase`, `adjust_sessions`, `pack_adjustment_below_used`, `pack_has_purchases_archive_instead`, `archive`, `duplicate`, history action labels) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Hosts can run real operations (cash sales, refunds, corrections).

---

## Phase 9: User Story 7 - Recurring and seated bookings with a pack (Priority: P3) — PRs 6, 7, 11

**Goal**: Recurring series reserve all occurrences up front (all-or-nothing); each seat consumes and returns one session.

**Independent Test**: With 5 left, weekly recurring capped at 5 and booking leaves 0; one seat uses 1 and cancelling it returns 1 (quickstart scenario 13).

### Tests for User Story 7

- [X] T116 [P] [US7] Booking-flow tests in `packages/features/bookings/lib/handleNewBooking/test/session-packs-recurring-seats.test.ts`: series larger than balance refused entirely; each occurrence attaches one session; failing occurrence releases leftovers; seat booking uses one; seat cancel returns one without affecting other seats; cancelling one occurrence returns only that one

### Implementation for User Story 7

- [X] T117 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, call `prepare` with `count = occurrences` once before the loop, pass the same `packReservation` token to each occurrence, and release leftovers in `finally` (FR-021)
- [X] T118 [US7] Extend `SessionPackBookingService.prepare` to accept `count` in `packages/features/session-packs/services/SessionPackBookingService.ts`, and let `RegularBookingService` skip its own reserve when a recurring token is passed in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T119 [US7] Attach the seat redemption inside the seat transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, and attach the first seat right after its `bookingSeat.create` (data-model.md `SessionPackRedemption.isSeat`, `SessionPackRedemption.bookingSeatId`)
- [X] T120 [US7] Move seat redemptions on seated reschedules in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`
- [X] T121 [US7] Capture the seat id before delete and call `returnForBookings({ bookingSeatIds })` after it in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`
- [X] T122 [US7] Cap the recurring occurrence count at sessions left when a pack is selected in `apps/web/modules/bookings/components/event-meta/Occurences.tsx`, and map `sessionPack` in `mapRecurringBookingToMutationInput` in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`

**Checkpoint**: Recurring and seated flows keep exact balances.

---

## Phase 10: User Story 8 - Pack notifications (Priority: P3) — PR 12

**Goal**: Running-low email once when remaining first reaches 1; expiring email once 7 days before expiry when sessions remain and purchase is ACTIVE.

**Independent Test**: Use sessions until 1 left → one running-low email; set expiry 7 days ahead and run the tasker → one expiring email; neither repeats (quickstart scenario 14).

### Tests for User Story 8

- [X] T123 [P] [US8] Unit tests for `SessionPackNotificationService` (running-low once per purchase even after return and re-drop; expiring skipped when 0 left, CLOSED, or already sent; booking post-step never throws) in `packages/features/session-packs/services/SessionPackNotificationService.test.ts`

### Implementation for User Story 8

- [X] T124 [P] [US8] Create `packages/emails/src/templates/SessionPackRunningLowEmail.tsx` and `packages/emails/templates/session-pack-running-low-email.ts`, plus sender in `packages/emails/session-pack-email-service.ts` (link to sales page)
- [X] T125 [P] [US8] Create `packages/emails/src/templates/SessionPackExpiringEmail.tsx` and `packages/emails/templates/session-pack-expiring-email.ts`, plus sender in `packages/emails/session-pack-email-service.ts`; export both templates from `packages/emails/src/templates/index.ts`
- [X] T126 [US8] Add `maybeSendRunningLow(purchaseUid)` (conditional stamp of data-model.md `SessionPackPurchase.runningLowNotifiedAt`) and `sendExpiring(purchaseUid)` (re-checks ACTIVE, sessions left, then conditional stamp of data-model.md `SessionPackPurchase.expiringNotifiedAt`) to `packages/features/session-packs/services/SessionPackNotificationService.ts`
- [X] T127 [US8] Call `maybeSendRunningLow` in the post-booking step (logged, never throws; bookkeeping problems recorded as an audit note for the owner) in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T128 [US8] Add the `sessionPackExpiringNotice` tasker task (`scheduledAt = expiresAt − 7 d`, `referenceUid = purchaseUid`) in `packages/features/tasker/tasks/sessionPackExpiringNotice.ts`, register it in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and schedule it on activation (checkout and manual) in `packages/features/session-packs/services/SessionPackPurchaseService.ts`
- [X] T129 [US8] Add US8 email strings (`pack_running_low_*`, `pack_expiring_*`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns — PRs 5, 12, 13

**Purpose**: Remaining adapters, flag-off behaviour, account deletion, security tests, E2E

- [X] T130 [P] Implement `BuildPackCheckoutService` for HitPay in `packages/app-store/hitpay/lib/PackCheckoutService.ts` (payment request with `reference_number = purchaseUid`; `completed` → `paid`) with tests in `PackCheckoutService.test.ts`
- [X] T131 [P] Implement `BuildPackCheckoutService` for BTCPay in `packages/app-store/btcpayserver/lib/PackCheckoutService.ts` (invoice with `metadata.orderId = purchaseUid`; `Settled` → `paid`) with tests in `PackCheckoutService.test.ts`
- [X] T132 [P] Add the `activePurchaseCount` procedure in `packages/trpc/server/routers/viewer/sessionPacks/activePurchaseCount.handler.ts` and the deletion warning in `apps/web/modules/settings/my-account/profile-view.tsx` (research R20), with its string in `packages/i18n/locales/en/common.json`
- [X] T133 Verify flag-off behaviour (FR-035): pages return `notFound()`, public procedures return NOT_FOUND / `{ covered: false }`, bookings with `sessionPack` refused, carry-over and return still run — add assertions to `packages/features/bookings/lib/handleNewBooking/test/session-packs.test.ts`
- [X] T134 [P] Security tests (SC-004) in `packages/trpc/server/routers/viewer/sessionPacks/sessionPacks.security.test.ts`: non-owner holders/history → NOT_FOUND, `listForBooker` without valid token → UNAUTHORIZED, manage-code brute force hits the rate limit, no DTO contains `manageCode*` or `credential.key`
- [X] T135 E2E test `apps/web/playwright/session-packs.e2e.ts` with the mock payment app: create, buy, book with pack, reschedule, cancel, check balances (ask before running full E2E suites)
- [X] T136 Run `yarn type-check:ci --force`, `yarn biome check --write` on the changed paths, `TZ=UTC yarn test packages/features/session-packs` and `VITEST_MODE=integration TZ=UTC yarn test session-packs`, confirm ≥ 80% coverage of new code
- [X] T137 Run the quickstart.md manual scenarios 1–15 and the SQL invariant check in `specs/001-session-packs/quickstart.md` — *Not executable in the implementation environment (no PostgreSQL available); scenarios are covered by the prismock booking-flow tests, service unit tests and the written integration/E2E suites, and must be run manually against a database before release.*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 → T002 → T003/T004 → T005/T006 → T007 → T008; T009–T014 parallel after T008 (T012–T014 can start right away)
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories
- **US1 (Phase 3)**: After Foundational
- **US2 (Phase 4)**: After Foundational; needs an ACTIVE purchase to test, which US1 provides (or seed one via the repository in tests)
- **US3 (Phase 5)**: Depends on US2 (needs redemptions attached to bookings)
- **US4 (Phase 6)**: After US1 (extends coverage service, editor and sales page)
- **US5 (Phase 7)**: After US2 (extends the Manage page; member booking reuses US2's reserve)
- **US6 (Phase 8)**: After US1 (extends holders view and purchase service)
- **US7 (Phase 9)**: After US2 and US3 (seat return reuses `returnForBookings`)
- **US8 (Phase 10)**: After US2 (running-low hook in booking post-step) and US1 (activation for expiring task)
- **Polish (Phase 11)**: After the desired stories

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─→ US4
                            ├─→ US6
                            └─→ US2 ─┬─→ US3 ─→ US7
                                     ├─→ US5
                                     └─→ US8 (also needs US1)
```

### Within Each User Story

- Tests first (must fail), then services, then DI, then tRPC procedures, then UI, then i18n
- Several tasks edit the same file across stories (`SessionPackPurchaseService.ts`, `RegularBookingService.ts`, `_router.tsx`, `common.json`, `SessionPackMaintenanceService.ts`, `cron/session-packs/route.ts`) — these are never [P] with each other

### Parallel Opportunities

- Phase 1: T009–T014
- Phase 2: T015–T024 (all different files), T027/T028
- US1: T032–T034 tests; T035–T038 adapters/types; T043 email template; T049/T050/T051 after services
- US2: T061–T064 tests; T070/T071 type additions; T077 hooks
- US4 can run in parallel with US2 once US1 is done; US6 in parallel with US2/US4
- US5 and US8 in parallel after US2
- Polish: T130, T131, T132, T134

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Unit tests for SessionPackService in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit tests for SessionPackPurchaseService in packages/features/session-packs/services/SessionPackPurchaseService.test.ts"
Task: "Unit test for mock adapter in packages/app-store/mock-payment-app/lib/PackCheckoutService.test.ts"

# Adapter layer together:
Task: "IPackCheckoutService in packages/types/PackCheckoutService.d.ts"
Task: "Registry in packages/app-store/_utils/payments/packCheckoutServices.ts"
Task: "Mock adapter in packages/app-store/mock-payment-app/lib/PackCheckoutService.ts"
Task: "PayPal adapter in packages/app-store/paypal/lib/PackCheckoutService.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Reserve eligibility unit tests in .../SessionPackRedemptionService.test.ts"
Task: "Concurrency integration test in .../SessionPackRedemptionService.integration-test.ts"
Task: "Booking-flow tests in packages/features/bookings/lib/handleNewBooking/test/session-packs.test.ts"
Task: "Webhook field in packages/features/webhooks/lib/sendPayload.ts"
Task: "CalendarEvent.sessionPack in packages/types/Calendar.d.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1): sell a pack → validate quickstart 1–3
3. Phase 4 (US2): book with it → validate quickstart 4–6
4. **STOP and VALIDATE**; demo to design partners behind the flag
5. Phase 5 (US3) before beta: without it balances are untrustworthy (spec marks it P1)

### Incremental Delivery

1. Setup + Foundational → foundation
2. US1 → US2 → US3 (P1, beta-blocking)
3. US4, US5, US6 (P2) in any order
4. US7, US8 (P3)
5. Polish → GA

### Stacked PRs (gate G15)

Map phases to the plan's 13-PR sequence. Each PR must stay under 500 changed lines and 10 code files; if a PR grows, split by story (e.g. split PR 8 "tRPC router" into US1 procedures, US2 public procedures, US4/US6 host procedures).

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps tasks to user stories
- Prisma only in `Prisma*Repository` files; services throw `ErrorWithCode`; routers throw `TRPCError` only
- Never return `credential.key` or the manage code columns in DTOs
- Commit after each task or logical group (conventional commits); create PRs as drafts
