---

description: "Task list for implementing Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Constitution gate G14, research R-20) and the repository rule `agents/rules/testing-coverage-requirements.md` require at least 80% coverage on new code. They also make the concurrency and idempotency integration tests mandatory. Test tasks are listed before implementation in each story; write them first and check that they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8, from spec.md)
- Every description names the exact file path(s)

## Path Conventions

This is the Cal.diy Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/session-packs/` (`lib/`, `repositories/`, `services/`, `di/`)
- DTOs: `packages/lib/dto/session-packs/`
- Payment adapters: `packages/app-store/<app>/lib/PackCheckoutService.ts` and `packages/app-store/_utils/payments/`
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/` (host) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (public)
- Emails: `packages/emails/`
- Web UI and routes: `apps/web/app/...` and `apps/web/modules/session-packs/` (tRPC hooks live here, never in `packages/features`)

Repository rules that apply to every task: use `select`, never `include`; no `as any`; `import type` for types; Prisma only in `*Repository.ts`; `ErrorWithCode` outside tRPC routers and `TRPCError` only inside them; app-store never imports from features, and features never import from tRPC; every UI string goes in `packages/i18n/locales/en/common.json`; DI follows `agents/rules/patterns-dependency-injection.md` (tokens → `*.module.ts` → `*.container.ts`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the slice skeleton, flag registration and DI tokens.

- [X] T001 Create the directory skeleton from plan.md "Project Structure": `packages/features/session-packs/{lib,repositories,services,di}/`, `packages/lib/dto/session-packs/`, `packages/trpc/server/routers/viewer/sessionPacks/`, `packages/trpc/server/routers/publicViewer/sessionPacks/` and `apps/web/modules/session-packs/{views,components,hooks}/`
- [X] T002 [P] Add `"session-packs"` to the `AppFlags` type in `packages/features/flags/config.ts` (research R-15)
- [X] T003 [P] Add `"session-packs": false` to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts` (research R-15)
- [X] T004 [P] Create `SESSION_PACKS_DI_TOKENS` in `packages/features/session-packs/di/tokens.ts`. It needs a token and a module token for each repository (pack, coverage, purchase, redemption, member, audit) and each service (`SessionPackService`, `SessionPackCoverageService`, `SessionPackPurchaseService`, `SessionPackRedemptionService`, `SessionPackBookingService`, `SessionPackAccessService`, `SessionPackNotificationService`, `SessionPackReconciliationService`). Spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`.
- [X] T005 [P] Add the shared error and status i18n keys to `packages/i18n/locales/en/common.json`:
  - every key in the "Error codes" table of `contracts/trpc-host.md`
  - `session_pack_cannot_be_used` ("This pack can't be used for this booking.")
  - `session_pack_unavailable`, `session_pack_checkout_failed`, `session_pack_link_invalid`, `session_pack_member_limit`, `session_pack_member_invalid`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, migrations, pure helpers, DTOs, repositories and the public-router skeleton that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The schema change (T006–T013) is the plan's G17 "Ask first" item. Deliver it as its own PR (research R-21, PR 1) and get reviewer sign-off before anything that depends on it merges.

### Schema and migrations

- [X] T006 Add the six enums to `packages/prisma/schema.prisma`, with exactly the values in data-model.md "Enums": `SessionPackCoverageStatus`, `SessionPackPurchaseStatus`, `SessionPackPurchaseSource`, `SessionPackRedemptionStatus`, `SessionPackAuditAction` and `SessionPackAuditActorType`
- [X] T007 Add model `SessionPack` to `packages/prisma/schema.prisma`, with its indexes and unique constraint from data-model.md "SessionPack". Fields: `SessionPack.uid`, `SessionPack.ownerId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId`, `SessionPack.paymentAppSlug`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.archivedAt` (types and `onDelete` per data-model.md)
- [X] T008 Add model `SessionPackCoverage` to `packages/prisma/schema.prisma`, with its unique constraint and indexes from data-model.md "SessionPackCoverage". Fields: `SessionPackCoverage.packId`, `SessionPackCoverage.eventTypeId`, `SessionPackCoverage.status`, `SessionPackCoverage.requestedById`, `SessionPackCoverage.decidedById`, `SessionPackCoverage.decidedAt`, `SessionPackCoverage.withdrawnAt`
- [X] T009 Add model `SessionPackPurchase` to `packages/prisma/schema.prisma`, with its indexes and `@@unique([externalPaymentId])` from data-model.md "SessionPackPurchase". Fields: `SessionPackPurchase.uid`, `SessionPackPurchase.packId` (`onDelete: Restrict`), `SessionPackPurchase.status`, `SessionPackPurchase.source`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.buyerLocale`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.amount`, `SessionPackPurchase.currency`, `SessionPackPurchase.paymentAppSlug`, `SessionPackPurchase.paymentCredentialId`, `SessionPackPurchase.externalPaymentId`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.closedAt`, `SessionPackPurchase.manageTokenHash`, `SessionPackPurchase.lowBalanceNotifiedAt`, `SessionPackPurchase.expiryNotifiedAt`
- [X] T010 Add model `SessionPackMember` to `packages/prisma/schema.prisma`, with `@@unique([purchaseId, email])` and `@@index([email])` from data-model.md "SessionPackMember". Fields: `SessionPackMember.purchaseId`, `SessionPackMember.name`, `SessionPackMember.email`
- [X] T011 Add model `SessionPackRedemption` to `packages/prisma/schema.prisma`, with its indexes and self-relation from data-model.md "SessionPackRedemption". Fields: `SessionPackRedemption.purchaseId`, `SessionPackRedemption.status`, `SessionPackRedemption.reservationId`, `SessionPackRedemption.reservedUntil`, `SessionPackRedemption.bookingId`, `SessionPackRedemption.attendeeId`, `SessionPackRedemption.redeemedByEmail`, `SessionPackRedemption.carriedOverFromId`, `SessionPackRedemption.usedAt`, `SessionPackRedemption.returnedAt`
- [X] T012 Add model `SessionPackAuditEntry` to `packages/prisma/schema.prisma`, with `@@index([purchaseId, createdAt])` from data-model.md "SessionPackAuditEntry". Fields: `SessionPackAuditEntry.purchaseId`, `SessionPackAuditEntry.action`, `SessionPackAuditEntry.actorType`, `SessionPackAuditEntry.actorUserId`, `SessionPackAuditEntry.actorEmail`, `SessionPackAuditEntry.bookingId` and `SessionPackAuditEntry.redemptionId` (plain columns, no FK), `SessionPackAuditEntry.sessionsTotalBefore`/`After`, `SessionPackAuditEntry.sessionsUsedBefore`/`After`, `SessionPackAuditEntry.note`, `SessionPackAuditEntry.metadata`
- [X] T013 Add the back-relations listed in data-model.md "Changes to existing models" to `User`, `EventType`, `Credential`, `Booking` and `Attendee` in `packages/prisma/schema.prisma`. Relations only; no new columns.
- [X] T014 Generate `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql` with `yarn prisma migrate dev --create-only --name add_session_packs`. Then append the hand-written SQL from data-model.md:
  - the `SessionPackPurchase.sessionsUsed` / `SessionPackPurchase.sessionsTotal` CHECK constraint
  - the two partial unique indexes on `SessionPackRedemption.attendeeId` and `SessionPackRedemption.bookingId` (`WHERE status = 'USED'`)
- [X] T015 [P] Create `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql`. It inserts slug `session-packs` with `enabled = false` and type `OPERATIONAL`, `ON CONFLICT ("slug") DO NOTHING` (`agents/rules/data-prisma-feature-flags.md`).
- [X] T016 Run `yarn prisma generate` and check that the new Prisma client types compile (`yarn type-check:ci --force`)

### Pure helpers and validation

- [X] T017 [P] Implement `normalizeEmail(email) = email.trim().toLowerCase()` in `packages/features/session-packs/lib/normalizeEmail.ts`, with unit tests in `packages/features/session-packs/lib/normalizeEmail.test.ts` (FR-043, research R-17). It is used for `SessionPackPurchase.buyerEmail`, `SessionPackMember.email`, `SessionPackRedemption.redeemedByEmail` and `SessionPackAuditEntry.actorEmail` (data-model.md).
- [X] T018 [P] Implement the Zod schemas from data-model.md "Validation summary" in `packages/features/session-packs/lib/schemas.ts`:
  - `packInputSchema`, for `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessionCount`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId` and `SessionPack.maxPurchasesPerEmail`, plus `eventTypeIds`
  - `checkoutInputSchema`, for `SessionPackPurchase.buyerName` and `SessionPackPurchase.buyerEmail`
  - `memberInputSchema`, for `SessionPackMember.name` and `SessionPackMember.email`
  - `adjustSessionsInputSchema`, for `SessionPackAuditEntry.note`
  - `bookingPackFieldsSchema`

  Add unit tests in `packages/features/session-packs/lib/schemas.test.ts` covering every boundary, including the reserved slug `embed`.
- [X] T019 [P] Implement the pack access token in `packages/features/session-packs/lib/packAccessToken.ts`, with unit tests in `packages/features/session-packs/lib/packAccessToken.test.ts` (research R-5, contracts/trpc-public.md):
  - `signPackAccessToken({ email, purchaseUid? })` and `verifyPackAccessToken(token)` using `jose` HS256
  - the key is derived from `NEXTAUTH_SECRET` with context label `session-packs`
  - claims: `sub` (normalised email), `scope: "session-packs"`, 24 h `exp`, optional `pid`
  - an invalid or expired token returns `null` and never throws
- [X] T020 [P] Implement `generateManageToken()` and `hashManageToken(token)` in `packages/features/session-packs/lib/manageToken.ts`, with unit tests in `packages/features/session-packs/lib/manageToken.test.ts`. `generateManageToken()` returns the clear token (32 random bytes, base64url) and its SHA-256 hex hash, which is stored in `SessionPackPurchase.manageTokenHash` (data-model.md, research R-11).
- [X] T021 [P] Implement the derived values `sessionsLeft(purchase)` and `isUsable(purchase, now)` in `packages/features/session-packs/lib/purchaseState.ts`, with unit tests in `packages/features/session-packs/lib/purchaseState.test.ts` (data-model.md "Derived values"; `SessionPackPurchase.status`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`; A-8)

### DTOs

- [X] T022 [P] Create the pack DTOs and their status unions in `packages/lib/dto/session-packs/SessionPackDto.ts`: `SessionPackListItemDto`, `SessionPackDto`, `CoverageDto`, `PublicPackDto`, `PublicPackListItemDto`, and `SessionPackCoverageStatusDto` as a string-literal union. Shapes are in contracts/trpc-host.md and contracts/trpc-public.md.
- [X] T023 [P] Create the purchase DTOs and their status unions in `packages/lib/dto/session-packs/SessionPackPurchaseDto.ts`: `HolderRowDto`, `HolderDetailDto`, `YourSessionsPurchaseDto`, `ManagePackDto`, and `SessionPackPurchaseStatusDto` / `SessionPackRedemptionStatusDto` / `SessionPackAuditActionDto` as string-literal unions. Shapes are in contracts/trpc-host.md and contracts/trpc-public.md. No DTO includes `SessionPackPurchase.manageTokenHash`.

### Repositories (Prisma only here; generic method names, no business logic)

- [X] T024 [P] Implement `PrismaSessionPackRepository` in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts`, with constructor injection of `PrismaClient` and `select` only. Methods:
  - `create`, `update`, `findByUid`, `findByUidAndOwnerId`, `findByOwnerIdAndSlug`, `listByOwnerId` (with purchase counts and coverage counts by status)
  - `findPublishedByUsernameAndSlug`, `listPublishedByUsername`. "Published" filters on `SessionPack.archivedAt`, `SessionPack.paymentCredentialId` and approved coverage (data-model.md "Rules")
  - `setArchivedAt`
  - `deleteByIdIfNoPurchases` (a conditional delete)
  - `deleteAllByOwnerId` (deletes purchases first, then packs; data-model.md "Account deletion")
- [X] T025 [P] Implement `PrismaSessionPackCoverageRepository` in `packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts`. Methods:
  - `createMany`, `deleteByPackIdAndEventTypeIds`, `listByPackId`
  - `findApprovedByPackIdAndEventTypeId` (also checks `EventType.hidden = false`)
  - `existsApprovedForEventTypeOnPublishedPack`
  - `listByEventTypeOwnerId`, `countPendingByEventTypeOwnerId`
  - `updateStatus`, which writes `SessionPackCoverage.status`, `SessionPackCoverage.decidedById`, `SessionPackCoverage.decidedAt` and `SessionPackCoverage.withdrawnAt` (data-model.md)
  - `searchEligibleEventTypes({ query, cursor, limit })`. It matches `hidden = false`, `teamId IS NULL`, `userId IS NOT NULL`, and the title, owner name or username containing the query, case-insensitive (contracts/trpc-host.md, research R-9)
- [X] T026 [P] Implement `PrismaSessionPackPurchaseRepository` in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts`. Methods:
  - `createWithPerEmailLimit` runs in one transaction under `pg_advisory_xact_lock(hashtext(packId || ':' || email))`. It counts `ACTIVE` purchases plus `AWAITING_PAYMENT` purchases younger than 24 h, then inserts (data-model.md "Per-email limit"; `SessionPack.maxPurchasesPerEmail`, `SessionPackPurchase.status`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.createdAt`).
  - `activateIfAwaitingPayment`: a conditional update that sets `SessionPackPurchase.activatedAt` and `SessionPackPurchase.expiresAt`. It writes the audit entry in the same transaction and returns whether a row changed.
  - `setExternalPaymentId`
  - lookups: `findByUid`, `findByUidAndPackOwnerId`, `findByManageTokenHash`
  - `listUsableByEmail`, which matches the buyer email or member email and uses `listByOwnerId` with cursor pagination
  - `adjustSessionsTotal`: a conditional update bounded by the CHECK constraint, with audit in the same transaction
  - `closeIfActive`, `replaceManageTokenHash`
  - `setLowBalanceNotifiedAtIfNull` / `clearLowBalanceNotifiedAt` (`SessionPackPurchase.lowBalanceNotifiedAt`) and `setExpiryNotifiedAtIfNull` (`SessionPackPurchase.expiryNotifiedAt`)
  - `listAwaitingPaymentCreatedAfter`, `discardAwaitingPaymentCreatedBefore`, `listExpiringBetween`, with cursor pagination and batches of 100
- [X] T027 [P] Implement `PrismaSessionPackRedemptionRepository` in `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts`. Each method runs as a single transaction and writes its audit entry in the same transaction (research R-2, R-7, R-8; data-model.md "Redemption state machine"):
  - `reserveSessions(purchaseId, n, redeemedByEmail)`: a conditional `UPDATE … SET "sessionsUsed" = "sessionsUsed" + n WHERE status='ACTIVE' AND (expiresAt IS NULL OR expiresAt > now()) AND "sessionsUsed" + n <= "sessionsTotal"`, then creates n `RESERVED` rows with one `SessionPackRedemption.reservationId` and `SessionPackRedemption.reservedUntil` = now + 15 min
  - `attach(reservationId, bookingId, attendeeId)`: one `RESERVED` row becomes `USED`, setting `SessionPackRedemption.bookingId`, `SessionPackRedemption.attendeeId` and `usedAt`, and clearing `reservedUntil`
  - `releaseUnattached(reservationId)`
  - `markReturnedByBookingIds({ bookingIds?, attendeeIds? })`: `WHERE status='USED'`, decrementing per purchase from a map
  - `carryOver(fromBookingId, toBookingId, toAttendeeId)`: creates a new row with `SessionPackRedemption.carriedOverFromId`; `sessionsUsed` is unchanged
  - `updateBookingIdForAttendees`
  - `findUsedByBookingId`, `listUpcomingByPurchaseIds`, `listByPurchaseId`
  - `findStaleReserved(before)`, `findOrphanedUsed` (research R-7 "not superseded" rule)
- [X] T028 [P] Implement `PrismaSessionPackMemberRepository` in `packages/features/session-packs/repositories/PrismaSessionPackMemberRepository.ts`. Methods:
  - `addWithLimit`: one transaction that runs `SELECT … FOR UPDATE` on the purchase, counts members and inserts (data-model.md "SessionPackMember" rules; `SessionPackMember.email`, `SessionPackMember.name`)
  - `deleteByPurchaseIdAndEmail`, `listByPurchaseId`
- [X] T029 [P] Implement `PrismaSessionPackAuditRepository` in `packages/features/session-packs/repositories/PrismaSessionPackAuditRepository.ts`, with `create(entry, tx?)` and `listByPurchaseId`. Fields: `SessionPackAuditEntry.action`, `SessionPackAuditEntry.actorType`, `SessionPackAuditEntry.note`, `SessionPackAuditEntry.metadata` (data-model.md).
- [X] T030 Create DI modules for the six repositories in `packages/features/session-packs/di/PrismaSessionPack*Repository.module.ts`, using the `bindModuleToClassOnToken` pattern with the prisma module loader. Depends on T024–T029.
- [X] T031 Write repository integration tests against real Postgres in `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.integration-test.ts`. Cases:
  - `reserveSessions` under `Promise.all` concurrency with 1 session left: exactly one succeeds (US2-6, SC-003)
  - the CHECK constraint rejects overspend
  - `markReturnedByBookingIds` called twice changes the balance once (US3-6)
  - `carryOver` keeps `sessionsUsed`
  - the partial unique indexes reject a second `USED` row per booking or attendee
  - every test asserts the balance invariant `sessionsUsed = count(RESERVED + USED)`
- [X] T032 [P] Write integration tests in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.integration-test.ts`:
  - `activateIfAwaitingPayment` called twice changes one row (US1-5)
  - `createWithPerEmailLimit` under concurrency never exceeds `SessionPack.maxPurchasesPerEmail`
  - `adjustSessionsTotal` bounds hold

### Shared infrastructure for public endpoints and gating

- [X] T033 [P] Implement `SessionPackFeatureGate` in `packages/features/session-packs/services/SessionPackFeatureGate.ts`. It wraps `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")` and is injected into services. Add its DI module in `packages/features/session-packs/di/SessionPackFeatureGate.module.ts` (research R-15).
- [X] T034 [P] Create the public router skeleton in `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts` and mount it as `sessionPacks` in `packages/trpc/server/routers/publicViewer/_router.tsx`. Add the helper `rateLimitSessionPacks({ op, req, email? })` in `packages/trpc/server/routers/publicViewer/sessionPacks/rateLimit.ts`. It calls `checkRateLimitAndThrowError` (`rateLimitingType: "core"`) with the identifiers `sessionPacks:<op>:ip:<hash>` and `sessionPacks:<op>:email:<hash>` (FR-042, research R-13).
- [X] T035 [P] Create the host router skeleton in `packages/trpc/server/routers/viewer/sessionPacks/_router.ts` and register it as `sessionPacks` in `packages/trpc/server/routers/viewer/_router.tsx`. Add the shared guard `assertSessionPacksAccess(ctx, { requirePaymentApp, allowWhenFlagOff })` in `packages/trpc/server/routers/viewer/sessionPacks/util.ts`. It enforces the flag (`NOT_FOUND`) and the installed-payment-app check (`FORBIDDEN session_packs_requires_payment_app`) (contracts/trpc-host.md "Common rules").

**Checkpoint**: The schema is migrated, the repositories pass their integration tests, and both routers are mounted. User story work can begin.

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host with a payment app creates a pack. A client buys it on the public sales page through the host's payment app. The purchase activates exactly once on an exact-amount confirmation, the buyer gets "Pack purchased" with a Manage pack link, and the host sees the buyer under **Packs → Holders**.

**Independent Test**: quickstart.md S1. With the flag on and mock-payment-app installed, create a pack, buy it from a private window, and check: the purchase is `ACTIVE` with the right total and expiry, one email was sent, the buyer is listed under Holders, the duplicate return URL is idempotent, the per-email limit holds, and delete/archive behave as specified.

### Tests for User Story 1 ⚠️

- [X] T036 [P] [US1] Unit-test `SessionPackService` with fake repositories in `packages/features/session-packs/services/SessionPackService.test.ts`. Cases:
  - slug uniqueness and the reserved slug
  - `price ≥ minimumAmount`
  - the credential must belong to the owner and support packs
  - own event types become `APPROVED` and others `PENDING`
  - hidden or team event types are rejected
  - duplicate slug suffixes
  - delete is refused when purchases exist (FR-001)
  - archive
  - session count and price edits don't touch purchases (FR-004)
- [X] T037 [P] [US1] Unit-test `SessionPackPurchaseService` in `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`. Cases:
  - `startCheckout` copies the values from the pack
  - the per-email limit returns `session_pack_purchase_limit_reached`
  - `confirmPayment`: exact match activates; an amount or currency mismatch writes `PAYMENT_MISMATCH` and doesn't activate; duplicate confirmation sends exactly one email (US1-5); `pending` and `failed` leave the purchase unchanged
  - `addHolder` is `ACTIVE`/`MANUAL` immediately and sends the email
  - `expiresAt = activatedAt + validityDays`, or null
- [X] T038 [P] [US1] Unit-test the mock and Stripe adapters with the SDK mocked in `packages/app-store/mock-payment-app/lib/PackCheckoutService.test.ts` and `packages/app-store/stripepayment/lib/PackCheckoutService.test.ts`: request mapping, `calpack_<uid>` reference, status mapping, minimum amounts (contracts/pack-checkout-service.md "Tests")
- [X] T039 [P] [US1] Unit-test the PayPal and HitPay adapters in `packages/app-store/paypal/lib/PackCheckoutService.test.ts` and `packages/app-store/hitpay/lib/PackCheckoutService.test.ts`: minor-unit conversion both ways, server-side capture on return (PayPal), status mapping

### Payment checkout capability

- [X] T040 [US1] Create the `IPackCheckoutService`, `PackCheckoutRequest`, `PackCheckoutSession` and `PackCheckoutStatus` types in `packages/types/PackCheckoutService.d.ts`, exactly as in contracts/pack-checkout-service.md "Interface"
- [X] T041 [US1] Create the hand-written registry `PackCheckoutServiceMap` in `packages/app-store/_utils/payments/packCheckoutServices.ts` (lazy imports keyed by app `dirName`: `stripepayment`, `paypal`, `hitpay`, `mock-payment-app`). Add `getPackCheckoutService(credentialId)` and `appSupportsPacks(dirName)` in `packages/app-store/_utils/payments/getPackCheckoutService.ts`. The credential is read with `select` (`id`, `key`, `app.dirName`), and the key is never returned. Don't touch `*.generated.ts`.
- [X] T042 [P] [US1] Implement `BuildPackCheckoutService` in `packages/app-store/mock-payment-app/lib/PackCheckoutService.ts`, for dev, test and E2E only:
  - `createCheckout` returns `externalId = mock_<purchaseUid>_<amount>_<currency>` and `redirectUrl = successUrl`
  - `getCheckoutStatus` decodes that id and returns `paid` with the encoded amount and currency
  - `minimumAmount` returns 1

  Decision: this keeps the mock stateless, so no mock state table or route is needed.
- [X] T043 [P] [US1] Implement `BuildPackCheckoutService` for Stripe in `packages/app-store/stripepayment/lib/PackCheckoutService.ts`:
  - `checkout.sessions.create` / `retrieve` on the connected account (`stripeAccount: key.stripe_user_id`)
  - the per-currency minimum table, defaulting to 50

  See contracts/pack-checkout-service.md "v1 implementations".
- [X] T044 [P] [US1] Implement `BuildPackCheckoutService` for PayPal in `packages/app-store/paypal/lib/PackCheckoutService.ts`, reusing the existing client in `packages/app-store/paypal/lib/Paypal.ts`:
  - create an order with `custom_id = calpack_<uid>`
  - capture server-side when the order is `APPROVED`
  - `COMPLETED` maps to `paid`, with the amount converted back to minor units
- [X] T045 [P] [US1] Implement `BuildPackCheckoutService` for HitPay in `packages/app-store/hitpay/lib/PackCheckoutService.ts`, reusing the existing HitPay client code in `packages/app-store/hitpay/lib/`:
  - a payment request with `reference_number = calpack_<uid>` and `redirect_url`
  - status comes from `GET payment-requests/{id}`
- [X] T046 [US1] Add the injectable pack-payment hook registry in `packages/app-store/_utils/payments/packPaymentHooks.ts`: `registerPackPaymentHooks({ onPackPaymentEvent, onBookingsCancelled })` and getters, with no imports from features. Add the additive `calpack_` branch to `packages/app-store/paypal/api/webhook.ts` and `packages/app-store/hitpay/api/webhook.ts`: call `onPackPaymentEvent(purchaseUid)` and return 200, never trusting body amounts (contracts/http-routes.md).
- [X] T047 [US1] Register the hooks from the web app in `apps/web/lib/session-packs/registerPackPaymentHooks.ts`: `onPackPaymentEvent` → `SessionPackPurchaseService.confirmPayment`. Import it from `apps/web/pages/api/integrations/paypal/webhook.ts` and `apps/web/pages/api/integrations/[...args].ts`, the HitPay route.

### Services

- [X] T048 [US1] Implement `SessionPackService` in `packages/features/session-packs/services/SessionPackService.ts`, covering `create`, `update` (with the coverage diff), `duplicate`, `archive`, `delete`, `list`, `get` and `paymentApps`. Validation and rules:
  - `SessionPack.slug` uniqueness per owner, and the reserved `embed`
  - `SessionPack.price` ≥ `minimumAmount(SessionPack.currency)` from the selected app
  - `SessionPack.paymentCredentialId` is owned by the owner and its app supports packs; record `SessionPack.paymentAppSlug`
  - coverage rows: `SessionPackCoverage.status` is `APPROVED` for own event types and `PENDING` for others; `SessionPackCoverage.eventTypeId` must be a non-hidden personal event type
  - `canDelete`
  - duplicate uses the `-copy[-n]` slug suffix (data-model.md "SessionPack" rules)

  Throw `ErrorWithCode` with the contracts/trpc-host.md error keys. Pending-coverage notifications are added in US4 (T109).
- [X] T049 [US1] Implement `SessionPackCoverageService.searchEventTypes` in `packages/features/session-packs/services/SessionPackCoverageService.ts`: 2–100 character query, limit ≤ 20, cursor pagination, returns `isOwn` (FR-005, research R-9). Approval methods are added in US4.
- [X] T050 [US1] Implement `SessionPackPurchaseService` in `packages/features/session-packs/services/SessionPackPurchaseService.ts`, covering `startCheckout`, `confirmPayment`, `addHolder`, `listHolders` and `discardStaleCheckouts`:
  - **`startCheckout`** copies `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.amount`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.paymentAppSlug` and `SessionPackPurchase.paymentCredentialId` from the pack. It normalises `SessionPackPurchase.buyerEmail`, stores `SessionPackPurchase.buyerLocale`, generates `SessionPackPurchase.manageTokenHash`, enforces `SessionPack.maxPurchasesPerEmail`, calls `createCheckout` and stores `SessionPackPurchase.externalPaymentId`.
  - **`confirmPayment`** follows rules 1–5 of contracts/pack-checkout-service.md "Confirmation rules".
  - **`addHolder`**: source `MANUAL`, `SessionPackPurchase.amount` 0, active immediately, audit `MANUAL_ADD`.
  - **`listHolders`**: owner-scoped, excludes `DISCARDED` by default.
  - **`discardStaleCheckouts`**: `AWAITING_PAYMENT` older than 24 h becomes `DISCARDED` (A-13).
  - Emails are sent only by the caller that activated, and best-effort (FR-027).
- [X] T051 [US1] Implement `sendPackPurchasedEmail` in `packages/features/session-packs/services/SessionPackNotificationService.ts`. It builds the manage URL `/manage-pack/{token}` from the clear token passed in by the caller, loads covered event types, and calls the email service inside try/catch with `logger.error` (FR-027, FR-036).
- [X] T052 [P] [US1] Create the `PackPurchasedEmail` `BaseEmail` subclass in `packages/emails/templates/pack-purchased-email.ts` and its React template in `packages/emails/src/templates/PackPurchasedEmail.tsx`. It shows the pack title, owner name, sessions, expiry or "no expiry", covered event types with links, and the Manage pack link, using the recipient's locale (contracts/emails-and-webhooks.md).
- [X] T053 [US1] Create `packages/emails/session-pack-email-service.ts`, modelled on `packages/emails/auth-email-service.ts`, with `sendPackPurchasedEmail`. Later stories add their send functions here.
- [X] T054 [US1] Create DI modules and containers in `packages/features/session-packs/di/`:
  - `SessionPackService.module.ts` / `.container.ts`
  - `SessionPackCoverageService.module.ts` / `.container.ts`
  - `SessionPackPurchaseService.module.ts` / `.container.ts`
  - `SessionPackNotificationService.module.ts` / `.container.ts`

  Each wires its repositories, `SessionPackFeatureGate` and `getPackCheckoutService`.

### tRPC

- [X] T055 [US1] Add the host procedures to `packages/trpc/server/routers/viewer/sessionPacks/`: `list`, `get`, `paymentApps`, `create`, `update`, `duplicate`, `archive`, `delete`, `searchEventTypes`, `holders.list` and `holders.add`. Each has a `<name>.handler.ts` and `<name>.schema.ts`, reuses `packages/features/session-packs/lib/schemas.ts`, calls `assertSessionPacksAccess` and the service containers, and returns DTOs. `searchEventTypes` is rate limited per user (contracts/trpc-host.md).
- [X] T056 [US1] Add the public procedures to `packages/trpc/server/routers/publicViewer/sessionPacks/`: `pack`, `listForProfile`, `startCheckout` and `checkoutStatus` (`<name>.handler.ts` + `<name>.schema.ts`). Each is rate limited through `rateLimitSessionPacks`. `pack` groups approved, non-hidden coverages by host (FR-009) and sets `available` from `SessionPack.paymentCredentialId`. When the flag is off, procedures return `null` or an empty result (contracts/trpc-public.md).

### Web UI and routes

- [X] T057 [P] [US1] Create tRPC hooks in `apps/web/modules/session-packs/hooks/useSessionPacks.ts` (host list, get, create, update, duplicate, archive, delete, paymentApps, searchEventTypes, holders) and `apps/web/modules/session-packs/hooks/usePublicPack.ts` (pack, listForProfile, startCheckout, checkoutStatus)
- [X] T058 [US1] Create `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`. The session, flag and payment-app checks go in `page.tsx`, not `layout.tsx`. It renders `apps/web/modules/session-packs/views/packs-listing-view.tsx` with the **Packs** and **Holders** tabs, **New pack** and **Add holder**. Without a payment app it shows an empty state linking to `/apps/categories/payment`; when the user only has apps without pack support, it shows the explanatory empty state (US1-2, A-17, plan "A-17 deviation").
- [X] T059 [US1] Create `apps/web/app/(use-page-wrapper)/packs/[uid]/page.tsx`, which handles `new` and edit, with an owner check in `page.tsx`. Add `apps/web/modules/session-packs/views/pack-editor-view.tsx` with the FR-002 fields, including the payment-app picker that disables unsupported apps with "Not yet supported for packs". Add the actions Duplicate, Archive, and Delete (only shown when `canDelete`).
- [X] T060 [P] [US1] Create the **Valid for** picker component in `apps/web/modules/session-packs/components/ValidForPicker.tsx`: debounced `searchEventTypes`, results with host name and avatar, and coverage status chips ("awaiting approval", "declined")
- [X] T061 [P] [US1] Create the **Add holder** dialog in `apps/web/modules/session-packs/components/AddHolderDialog.tsx` and the holders table in `apps/web/modules/session-packs/components/HoldersTable.tsx`, using `holders.list` / `holders.add`
- [X] T062 [US1] Create the sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`. It returns 404 when the pack is archived or the flag is off, and forwards to the existing event-type embed when `slug === "embed"` (research R-10). Add `apps/web/modules/session-packs/views/pack-sales-view.tsx`: pack details, covered event types grouped by host with avatars, a name and email form, `startCheckout`, then a redirect. Show "unavailable" when `available = false`, and the cancelled-checkout message when `?checkout=cancelled`.
- [X] T063 [P] [US1] Create the embeddable sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/embed/page.tsx`, following the existing `[user]/[type]/embed` wrapper
- [X] T064 [US1] Create the checkout return route `apps/web/app/api/session-packs/checkout/return/route.ts`. It is rate limited per IP, calls `confirmPayment(uid)`, then redirects `302` to `/packs/checkout/{uid}`. Create the result page `apps/web/app/(booking-page-wrapper)/packs/checkout/[purchaseUid]/page.tsx` with `apps/web/modules/session-packs/views/pack-checkout-result-view.tsx`: it polls `checkoutStatus` and shows no buyer data (contracts/http-routes.md).
- [X] T065 [US1] Add the **Event types / Packs** `HorizontalTabs` (`?tab=packs`) to `apps/web/modules/users/views/users-public-view.tsx`. The tab is shown only when the flag is on and `listForProfile` returns at least one pack, and it links to each sales page (research R-10).
- [X] T066 [P] [US1] Add the `packs` navigation item to `apps/web/modules/shell/navigation/Navigation.tsx` (icon `package`, href `/packs`, after **Availability**; shown when the flag is on and the user has a payment app) and the matching KBar entry to `apps/web/modules/shell/Kbar.tsx`
- [X] T067 [US1] Create the daily cron route `apps/web/app/api/cron/session-packs-daily/route.ts` with `CRON_API_KEY`/`CRON_SECRET` auth, modelled on `apps/web/app/api/cron/bookingReminder/`. For now it runs `discardStaleCheckouts` (FR-012, A-13); US8 adds the expiring job. Register it in `apps/web/vercel.json` (`15 3 * * *`) and add `.github/workflows/cron-session-packs-daily.yml`, modelled on `cron-bookingReminder.yml`.
- [X] T068 [US1] Make `packages/features/users/lib/deleteUser.ts` call `SessionPackRepository.deleteAllByOwnerId(userId)` through the container before the user row is deleted, because `SessionPackPurchase.packId` is `onDelete: Restrict` (data-model.md "Account deletion"). Check the tRPC user-delete handlers for the same path.
- [X] T069 [US1] Add every US1 UI and email string to `packages/i18n/locales/en/common.json`: Packs area, editor labels, Valid for, sales page, checkout result, profile tab, the empty states, and the "Pack purchased" email copy

**Checkpoint**: quickstart.md S1 passes. Packs can be created, sold and manually added, and holders are listed.

---

## Phase 4: User Story 2 - Client books with a pack using only their email (Priority: P1) 🎯 MVP

**Goal**: A verified holder sees **Your sessions** in the Booker, books with **Book with pack** without a payment step, and exactly one session is reserved atomically and attached to the booking or seat.

**Independent Test**: quickstart.md S2. Create a purchase with **Add holder**, book a covered paid event type as the holder, and check:
- no payment step and no `Payment` row; `paid = true`
- the balance drops by 1
- the success screen shows "Paid with … · n left"
- concurrent last-session bookings let exactly one through
- every ineligible case gets the identical refusal

### Tests for User Story 2 ⚠️

- [X] T070 [P] [US2] Unit-test the FR-021 ordering in `packages/features/session-packs/lib/selectPurchaseOrder.test.ts`: covering purchases first; then `expiresAt` ascending, with no expiry last
- [X] T071 [P] [US2] Unit-test `SessionPackBookingService.resolvePackForBooking` in `packages/features/session-packs/services/SessionPackBookingService.test.ts`. Each of these must throw the identical `session_pack_cannot_be_used`:
  - flag off
  - missing or mismatched token
  - booker email ≠ token `sub`
  - not buyer or member
  - `CLOSED`, expired or `AWAITING_PAYMENT`
  - no sessions left
  - coverage not `APPROVED`
  - event type hidden
  - only one of the two fields sent

  Also test the success path, which returns the purchase and the redeeming email.
- [X] T072 [P] [US2] Unit-test `SessionPackAccessService` in `packages/features/session-packs/services/SessionPackAccessService.test.ts`:
  - `verifyEmail` mints a token only after `verifyCodeUnAuthenticated` succeeds
  - `lookup` with no token or an invalid token returns `{ purchases: [] }`
  - `lookup` returns buyer and member purchases, with `upcoming`
  - `eventTypeHasPacks` reveals nothing about emails
  - `bookingSummary` returns data only for the buyer or members
- [X] T073 [US2] Write the booking-flow integration test in `packages/features/session-packs/booking/packBooking.integration-test.ts`, using the `bookingScenario` helpers:
  - pack booking: `paid = true`, no `Payment`, redemption `USED`, response `sessionPack`
  - requires-confirmation booking is created `PENDING` with a `USED` redemption
  - a booking failure after reserve releases the reservation
  - two concurrent bookings for the last session: exactly one succeeds
  - seats: each seat uses one session
  - a non-pack booking is unchanged when no pack fields are sent

### Services and booking-flow integration

- [X] T074 [P] [US2] Implement `selectPurchaseOrder(purchases, eventTypeId)` in `packages/features/session-packs/lib/selectPurchaseOrder.ts` (FR-021)
- [X] T075 [US2] Implement `SessionPackRedemptionService.reserve(purchaseId, n, redeemedByEmail)`, `attach(reservationId, bookingId, attendeeId)` and `release(reservationId)` in `packages/features/session-packs/services/SessionPackRedemptionService.ts`. They delegate to `PrismaSessionPackRedemptionRepository`; a failed reserve throws `ErrorWithCode` `session_pack_cannot_be_used`. Add its DI module and container in `packages/features/session-packs/di/SessionPackRedemptionService.module.ts` / `.container.ts`.
- [X] T076 [US2] Implement `SessionPackAccessService` in `packages/features/session-packs/services/SessionPackAccessService.ts`, with its DI module and container in `packages/features/session-packs/di/`:
  - **`verifyEmail`** reuses `verifyCodeUnAuthenticated` from `packages/features/auth/lib/` and mints the token.
  - **`lookup`** lists usable purchases as buyer (`SessionPackPurchase.buyerEmail`) or member (`SessionPackMember.email`), applies `selectPurchaseOrder`, and maps to `YourSessionsPurchaseDto` with `upcoming` sessions.
  - **`eventTypeHasPacks`** and **`bookingSummary`**.
- [X] T077 [US2] Implement `SessionPackBookingService` in `packages/features/session-packs/services/SessionPackBookingService.ts`. Add its DI module in `packages/features/session-packs/di/SessionPackBookingService.module.ts` (contracts/booking-api.md "Server behaviour" steps 1–8):
  - `resolvePackForBooking({ sessionPackPurchaseUid, packAccessToken, bookerEmail, eventTypeId, n })`
  - `reserveForBooking(resolved, n)`, `attachToBooking`, `releaseOnFailure`
  - `buildResponseField(purchaseUid)`, which returns `{ purchaseUid, packTitle, sessionsLeft }`
- [X] T078 [US2] Add the optional `sessionPackPurchaseUid` and `packAccessToken` fields to `packages/features/bookings/lib/bookingCreateBodySchema.ts` (contracts/booking-api.md "Request body additions"). Make sure they are not copied into `metadata` or `responses`.
- [X] T079 [US2] Inject `sessionPackBookingService` as a new dependency in `packages/features/bookings/di/RegularBookingService.module.ts`, and add it to `RegularBookingService`'s deps interface in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T080 [US2] Wire the hook points into `packages/features/bookings/lib/service/RegularBookingService.ts` (research R-4, contracts/booking-api.md):
  1. Call `resolvePackForBooking` after input parsing.
  2. When a pack is resolved, treat the payment app price as 0, so `getRequiresConfirmationFlags` follows only `requiresConfirmation` and `handlePayment` is skipped.
  3. Reserve right before `createBooking`, after all existing checks.
  4. Attach after the booking is created, with `attendeeId` = the booker attendee.
  5. Release in a `try/finally` guard on failure.
  6. Add `sessionPack` to the response.
  7. Add the webhook payload field `sessionPack: { purchaseId }` (FR-041, research R-19).

  When no pack fields are present, the flow is untouched.
- [X] T081 [US2] Set `paid: true` on the created booking when a pack is applied, in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (FR-025)
- [X] T082 [US2] Add per-seat reserve and attach in `packages/features/bookings/lib/handleSeats/` (FR-032, A-5):
  - in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, bound to the new seat's `attendeeId`
  - in `packages/features/bookings/lib/handleSeats/handleSeats.ts`, the `sessionPack.purchaseId` webhook field
  - the first seat of a new seated booking binds to its first attendee, in `RegularBookingService.ts`

### Public API and Booker UI

- [X] T083 [US2] Add the public procedures `eventTypeHasPacks`, `verifyEmail`, `lookup` and `bookingSummary` to `packages/trpc/server/routers/publicViewer/sessionPacks/` (`<name>.handler.ts` + `<name>.schema.ts`). Each is rate limited per IP and per email, and returns the empty shape when the flag is off (contracts/trpc-public.md "Booker").
- [X] T084 [US2] Add the pack selection state to the Booker store in `packages/features/bookings/Booker/store.ts`: `selectedPackPurchaseUid`, `usePack` (checkbox), `packSessionsLeft`, and setters
- [X] T085 [P] [US2] Create `apps/web/modules/session-packs/hooks/usePackAccessToken.ts`. It reads and writes `sessionStorage["cal.sessionPacks.token"]`, decodes `sub` and `exp` client-side for display only, and handles missing storage in embeds. Create `apps/web/modules/session-packs/hooks/useYourSessions.ts`, which wraps `eventTypeHasPacks`, `lookup` and `verifyEmail`.
- [X] T086 [P] [US2] Create the **Your sessions** panel in `apps/web/modules/session-packs/components/YourSessionsPanel.tsx`:
  - each item shows pack title, host, "{left} of {total} left", "valid until {date}", and upcoming sessions with links
  - pre-select the first covering purchase with **Use a session from this pack** ticked
  - allow picking another purchase or unticking

  Also create the generic prompt `apps/web/modules/session-packs/components/HaveAPackPrompt.tsx` (FR-019–FR-021).
- [X] T087 [US2] Integrate the prompt and panel into `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`:
  - show the prompt when `hasPacks` is true and there is no token
  - **Verify** reuses the existing `useVerifyEmail` / `VerifyCodeDialog` flow, then calls `verifyEmail`, and the same code also fills `verificationCode` when the event type requires it (US2-10)
  - show the panel only when the token `sub` equals the entered email
  - the submit label becomes `book_with_pack` while a pack is selected (FR-022)
  - with no token, or a different email, the Booker behaves exactly as today (US2-8)
- [X] T088 [US2] Send `sessionPackPurchaseUid` and `packAccessToken` with the booking request when a pack is selected, in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`
- [X] T089 [P] [US2] Hide the price in `apps/web/modules/bookings/components/event-meta/Details.tsx` when the store says a pack is selected (FR-022)
- [X] T090 [US2] Show "Paid with {packTitle} · {sessionsLeft} left" on the success screen in `apps/web/modules/bookings/views/bookings-single-view.tsx`. The data comes from the booking response's `sessionPack`, or from `bookingSummary` with the stored token (research R-18).
- [X] T091 [US2] Add the US2 strings to `packages/i18n/locales/en/common.json`: "Your sessions", "Use a session from this pack", "Have a session pack? Verify your email to use it", `book_with_pack`, "{left} of {total} left", "valid until {date}", "Paid with {title} · {n} left"

**Checkpoint**: quickstart.md S1 and S2 pass. This is the MVP (US1 + US2).

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking fairly (Priority: P2)

**Goal**: A reschedule moves the session (carry-over) without spending or returning one. Every cancellation path returns the session exactly once. A reconciliation sweep catches anything missed.

**Independent Test**: quickstart.md S3. Reschedule a pack booking and check the balance is unchanged; cancel it and check +1 once (cancel twice to confirm idempotency); request a reschedule and check the session comes back; cancel via SQL, run the reconcile cron, and check the session is returned once.

### Tests for User Story 3 ⚠️

- [X] T092 [P] [US3] Unit-test `returnForBookings` and `carryOver` in `packages/features/session-packs/services/SessionPackRedemptionService.test.ts`: idempotency, returns on `CLOSED` or expired purchases still decrement, flag-off still works (A-20), and the audit actions `RETURNED` / `CARRIED_OVER`
- [X] T093 [US3] Write the cancellation-path integration test in `packages/features/session-packs/booking/packCancellation.integration-test.ts`, using `bookingScenario`. It covers every path in research R-7 and checks each returns exactly once:
  - `handleCancelBooking` (single, recurring series, seat)
  - `requestReschedule`
  - `confirm` reject (single and recurring)
  - credential deletion
  - `cancelAttendeeSeat`
  - `lastAttendeeDeleteBooking`

  It also checks that a reschedule followed by a cancel gives +1 in total (US3-4), that a reschedule of a booking on an expired or closed purchase succeeds (US3-5), and that the reconcile sweep returns orphans once and skips superseded reschedules.

### Implementation

- [X] T094 [US3] Add `returnForBookings({ bookingIds?, attendeeIds?, reason, actor })` and `carryOver({ fromBookingId, toBookingId, toAttendeeId })` to `packages/features/session-packs/services/SessionPackRedemptionService.ts`. Neither checks the flag, status or expiry (FR-031, A-20, research R-7/R-8). Both return the affected purchase ids so later notification hooks (US8) can use them.
- [X] T095 [US3] Add the reschedule carry-over in `packages/features/bookings/lib/service/RegularBookingService.ts`. When `rescheduleUid` is set and the original booking holds a `USED` redemption, call `carryOver` after the new booking is created, and ignore any pack fields sent. Add `sessionPack.purchaseId` to the `BOOKING_RESCHEDULED` webhook payload (contracts/booking-api.md "Reschedule", research R-19).
- [X] T096 [US3] Call `returnForBookings` from `packages/features/bookings/lib/handleCancelBooking.ts` for:
  - single cancellations
  - recurring-series cancellations, selecting booking ids with the same `where` before `updateMany`
  - seat cancellations (FR-029)
- [X] T097 [P] [US3] Call `returnForBookings({ attendeeIds })` from `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` and `returnForBookings({ bookingIds })` from `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts` (FR-032)
- [X] T098 [P] [US3] Keep redemptions attached during seat reschedules in `packages/features/bookings/lib/handleSeats/reschedule/` (research R-8):
  - update `bookingId` for moved attendees in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`
  - in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`, carry over by attendee before deleting or re-creating
  - confirm that `moveSeatedBookingToNewTimeSlot.ts` needs no change
- [X] T099 [P] [US3] Call `returnForBookings` from `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` (US3-3)
- [X] T100 [P] [US3] Call `returnForBookings` from the reject branch of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, for single and recurring bookings (US2-5)
- [X] T101 [P] [US3] Call `returnForBookings` in `packages/features/credentials/handleDeleteCredential.ts`, selecting booking ids before the bulk cancel
- [X] T102 [US3] Wire `onBookingsCancelled` into the HitPay cancel and failure paths in `packages/app-store/hitpay/api/callback.ts`, through the `packPaymentHooks` registry from T046, and register the handler (`returnForBookings`) in `apps/web/lib/session-packs/registerPackPaymentHooks.ts`
- [X] T103 [US3] Implement `SessionPackReconciliationService` in `packages/features/session-packs/services/SessionPackReconciliationService.ts`, with its DI module and container in `packages/features/session-packs/di/`. It runs in batches of 100 with cursor pagination (research R-6, R-7, R-16):
  - `confirmPendingPayments`: `AWAITING_PAYMENT` purchases younger than 24 h
  - `releaseStaleReservations`: `SessionPackRedemption.reservedUntil` < now
  - `returnOrphanedRedemptions`: cancelled, rejected or deleted bookings not superseded by a reschedule
- [X] T104 [US3] Create the reconcile cron route `apps/web/app/api/cron/session-packs-reconcile/route.ts` with `CRON_API_KEY`/`CRON_SECRET` auth. It returns `{ confirmed, released, returned }`. Register it in `apps/web/vercel.json` (`*/10 * * * *`) and add `.github/workflows/cron-session-packs-reconcile.yml`.

Decision: managed-event and round-robin reassignment (research R-7) need no explicit hook in v1. Only personal event types can be covered (R-9), and the reconciliation sweep (T103) catches any remaining path, including the vital and wipemycalother reschedule helpers.

**Checkpoint**: quickstart.md S3 passes. SC-004 holds across all listed paths.

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A pack can cover other users' public event types once their owners approve. Owners can decline or withdraw. Covered instructors see "Paid with pack" bookings, but never holder data.

**Independent Test**: quickstart.md S4.
1. As A, add B's event type; it shows "awaiting approval" and B gets an email.
2. The pack is not offered for B's event type yet.
3. B approves; booking works for existing purchases.
4. B sees the "Paid with pack" label; `holders.*` returns `NOT_FOUND` for B.
5. B withdraws; new pack bookings are refused.

### Tests for User Story 4 ⚠️

- [X] T105 [P] [US4] Unit-test the coverage decisions in `packages/features/session-packs/services/SessionPackCoverageService.test.ts`:
  - `PENDING` → `APPROVED` / `DECLINED`
  - `APPROVED` → `DECLINED` sets `SessionPackCoverage.withdrawnAt`
  - `DECLINED` → `APPROVED`
  - only the event type owner may decide
  - `count`
- [X] T106 [P] [US4] Write the integration test `packages/features/session-packs/booking/packCoverage.integration-test.ts`:
  - pending coverage refuses pack bookings
  - approval enables them for existing purchases (US4-4)
  - withdrawal refuses new bookings and leaves existing ones (FR-008)
  - the bookings-list projection for a covered instructor includes only the pack title

### Implementation

- [X] T107 [US4] Add `listRequests`, `countPending` and `decide` to `packages/features/session-packs/services/SessionPackCoverageService.ts`. They write `SessionPackCoverage.status`, `SessionPackCoverage.decidedById`, `SessionPackCoverage.decidedAt` and `SessionPackCoverage.withdrawnAt`, per contracts/trpc-host.md "Coverage requests" (FR-006, FR-007).
- [X] T108 [P] [US4] Create the `PackCoverageRequestEmail` class in `packages/emails/templates/pack-coverage-request-email.ts` and its template in `packages/emails/src/templates/PackCoverageRequestEmail.tsx`, linking to `/packs?tab=requests`. Add `sendPackCoverageRequestEmail` to `packages/emails/session-pack-email-service.ts`.
- [X] T109 [US4] Add `notifyCoverageRequested(coverageIds)` to `packages/features/session-packs/services/SessionPackNotificationService.ts`. It sends the email and, best-effort, a web push through `packages/features/notifications/sendNotification.ts`. Call it from `SessionPackService.create`, `update` and `duplicate` in `packages/features/session-packs/services/SessionPackService.ts` for rows created `PENDING` (US4-2).
- [X] T110 [US4] Add the procedures `coverageRequests.list`, `coverageRequests.count` and `coverageRequests.decide` to `packages/trpc/server/routers/viewer/sessionPacks/coverageRequests/`. They don't require a payment app (contracts/trpc-host.md).
- [X] T111 [US4] Add the **Requests** tab with a pending badge and Approve / Decline / Withdraw actions. The tab goes in `apps/web/modules/session-packs/views/packs-listing-view.tsx`; the list goes in the new `apps/web/modules/session-packs/components/CoverageRequestsList.tsx`. Allow `/packs` access in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` for users with pending requests and no payment app (Requests tab only).
- [X] T112 [US4] Show the **Packs** navigation item in `apps/web/modules/shell/navigation/Navigation.tsx` when the user has pending coverage requests, even without a payment app (contracts/http-routes.md "Navigation")
- [X] T113 [US4] Add the select-only projection `sessionPackRedemptions: { where: { status: "USED" }, select: { purchase: { select: { pack: { select: { title: true } } } } } }` to the bookings-list query in `packages/features/bookings/repositories/BookingRepository.ts` and/or `packages/trpc/server/routers/viewer/bookings/get.handler.ts`. Expose it as `paidWithPackTitle`. Never select holder, balance or token data (FR-035, research R-18).
- [X] T114 [US4] Show the "Paid with pack · {title}" badge in `apps/web/components/booking/BookingListItem.tsx` and on `/booking/[uid]` in `apps/web/modules/bookings/views/bookings-single-view.tsx` (title only, for organizers)
- [X] T115 [US4] Add the US4 strings to `packages/i18n/locales/en/common.json`: Requests tab, awaiting approval, approve, decline, withdraw, the coverage request email copy, and "Paid with pack · {title}"

**Checkpoint**: quickstart.md S4 passes.

---

## Phase 7: User Story 5 - Holder shares a pack with family or colleagues (Priority: P2)

**Goal**: The buyer manages the purchase through the bearer **Manage pack** link: view the balance and sessions, add or remove up to 5 members, rotate the link, and **Book with this pack** without an email code.

**Independent Test**: quickstart.md S5. Open the Manage pack link, add a member, book as the member after verifying, and check the booking appears on Manage pack. Also check that a sixth member is refused, that rotation invalidates the old link, and that **Book with this pack** pre-selects with no code.

### Tests for User Story 5 ⚠️

- [X] T116 [P] [US5] Unit-test the manage operations in `packages/features/session-packs/services/SessionPackAccessService.manage.test.ts`:
  - `getManage` mints a buyer token with `pid`
  - unknown or rotated token gives `session_pack_link_invalid`
  - `addMember` refuses a sixth member, the buyer's own email and duplicates (`SessionPackMember.email`)
  - no email is sent to members
  - `removeMember` leaves bookings intact
  - `rotateLink` replaces `SessionPackPurchase.manageTokenHash` and emails the buyer only
  - `requestLink` always returns `ok`
  - member changes are disabled when the flag is off, while `get` stays available read-only

### Implementation

- [X] T117 [US5] Add the manage operations to `packages/features/session-packs/services/SessionPackAccessService.ts` (contracts/trpc-public.md "Manage pack"; data-model.md `SessionPackMember.name`, `SessionPackMember.email`, `SessionPackPurchase.manageTokenHash`):
  - `getManage(token)`: look up by `hashManageToken`, build `ManagePackDto` with sessions (UPCOMING / PAST / CANCELLED), covered event types, `canBook`, and a buyer `packAccessToken` with `pid`
  - `addMember`, `removeMember`, `rotateLink`, `requestLink`
  - audit entries `MEMBER_ADDED`, `MEMBER_REMOVED` and `LINK_ROTATED` (`SessionPackAuditEntry.actorType` `BUYER`)
- [X] T118 [P] [US5] Create the `PackManageLinkEmail` class in `packages/emails/templates/pack-manage-link-email.ts` and its template in `packages/emails/src/templates/PackManageLinkEmail.tsx`. Add `sendPackManageLinkEmail` to `packages/emails/session-pack-email-service.ts` and a matching method to `packages/features/session-packs/services/SessionPackNotificationService.ts`.
- [X] T119 [US5] Add the public procedures `manage.get`, `manage.addMember`, `manage.removeMember`, `manage.rotateLink` and `manage.requestLink` to `packages/trpc/server/routers/publicViewer/sessionPacks/manage/`. Each is rate limited per IP (and per email for `requestLink`) (FR-042).
- [X] T120 [US5] Create `apps/web/app/(booking-page-wrapper)/manage-pack/[token]/page.tsx` with the headers `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` and metadata `robots: noindex`. Add `apps/web/modules/session-packs/views/manage-pack-view.tsx`, showing the pack, sessions left, expiry, status, members and every session linking to `/booking/{uid}` (FR-015).
- [X] T121 [P] [US5] Create `apps/web/modules/session-packs/components/MembersEditor.tsx` (add/remove, limit message) and `apps/web/modules/session-packs/components/BookWithThisPack.tsx`. **Book with this pack** lists covered event types, stores the minted token in `sessionStorage["cal.sessionPacks.token"]`, and opens `/{owner}/{eventSlug}?packPurchase={uid}`. Also add the **Request new link** action.
- [X] T122 [US5] Pre-select the purchase from the `packPurchase` query parameter when a matching stored token exists, with no extra verification (US5-6). Changes go in `apps/web/modules/session-packs/hooks/useYourSessions.ts` and `packages/features/bookings/Booker/store.ts`.
- [X] T123 [US5] Add the US5 strings to `packages/i18n/locales/en/common.json`: Manage pack page, members, member limit, invalid link, Book with this pack, Request new link, and the manage-link email copy

**Checkpoint**: quickstart.md S5 passes.

---

## Phase 8: User Story 6 - Host manages holders and balances (Priority: P3)

**Goal**: The pack owner sees full holder detail, adjusts session totals within bounds with a mandatory note, and closes purchases. Nobody else can.

**Independent Test**: quickstart.md S6. With a purchase that has bookings, check the detail data, check that a delta below the sessions in use is refused, add 2 sessions with a note (audit entry written), close the purchase, and check that new bookings are refused while upcoming ones remain. A non-owner gets `NOT_FOUND`.

### Tests for User Story 6 ⚠️

- [X] T124 [P] [US6] Unit-test `adjustSessions` and `close` in `packages/features/session-packs/services/SessionPackPurchaseService.holders.test.ts`:
  - `sessionsUsed ≤ total + delta ≤ 1000`, otherwise `session_pack_adjust_out_of_range` (US6-2)
  - an `ADJUSTED` audit entry with before and after values and `SessionPackAuditEntry.note`
  - `SessionPackPurchase.lowBalanceNotifiedAt` is cleared when the balance rises above 1
  - `close` is `ACTIVE` → `CLOSED` with audit
  - a non-owner gets not-found (US6-4)

### Implementation

- [X] T125 [US6] Add `getHolder`, `adjustSessions` and `close` to `packages/features/session-packs/services/SessionPackPurchaseService.ts`, scoped by owner. They use `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.closedAt` and `SessionPackAuditEntry.note` (FR-033, FR-034, A-14, A-15).
- [X] T126 [US6] Add the procedures `holders.get`, `holders.adjustSessions` and `holders.close` to `packages/trpc/server/routers/viewer/sessionPacks/holders/`. Let `holders.list` and `holders.get` work when the flag is off (`allowWhenFlagOff`), per the contracts/trpc-host.md exception.
- [X] T127 [US6] Create `apps/web/app/(use-page-wrapper)/packs/holders/[purchaseUid]/page.tsx`, with the owner check in `page.tsx`, and `apps/web/modules/session-packs/views/holder-detail-view.tsx`. The view shows members, redemptions (with booking links), the audit log, and the **Close purchase** confirmation.
- [X] T128 [P] [US6] Create the **Adjust sessions** dialog, with a required note and client-side bounds, in `apps/web/modules/session-packs/components/AdjustSessionsDialog.tsx`
- [X] T129 [US6] Add the US6 strings to `packages/i18n/locales/en/common.json`: holder detail, adjust sessions, note required, close purchase, audit action labels

**Checkpoint**: quickstart.md S6 passes.

---

## Phase 9: User Story 7 - Recurring bookings with a pack (Priority: P3)

**Goal**: A recurring series reserves N sessions all-or-nothing. The Booker caps occurrences at the sessions left, and each occurrence holds one session.

**Independent Test**: quickstart.md S7. With 4 left, check the occurrence input max is 4, that booking 4 gives 4 `USED` redemptions, that cancelling one gives +1, and that posting 5 directly is refused with no bookings created.

### Tests for User Story 7 ⚠️

- [X] T130 [US7] Write the integration test `packages/features/session-packs/booking/packRecurring.integration-test.ts`, using `bookingScenario`:
  - N occurrences give N `USED` redemptions
  - N greater than the sessions left refuses the whole series with no bookings and an unchanged balance (US7-2)
  - a mid-loop failure releases the unattached reservations
  - mismatched pack fields across occurrences are refused
  - cancelling one occurrence returns one session

### Implementation

- [X] T131 [US7] Add `resolveAndReserveSeries(firstOccurrence, occurrences)` to `packages/features/session-packs/services/SessionPackBookingService.ts`. It checks that all occurrences carry the same pack fields and reserves N once.
- [X] T132 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, reserve N before the per-occurrence loop and pass the server-only `packReservation: { reservationId }` to each occurrence. After the loop, release whatever is unattached, in a `finally` (research R-3).
- [X] T133 [US7] Make `packages/features/bookings/lib/service/RegularBookingService.ts` accept the server-only `packReservation`. With it, the regular path attaches to the given reservation instead of reserving, and it can never be set from the request body.
- [X] T134 [P] [US7] Cap the recurring occurrence input at `packSessionsLeft` from the Booker store while a pack is selected, in `apps/web/modules/bookings/components/event-meta/Occurences.tsx` (FR-030)

**Checkpoint**: quickstart.md S7 passes.

---

## Phase 10: User Story 8 - Pack emails keep the client informed (Priority: P3)

**Goal**: Booking emails carry a per-recipient "Paid with pack" block. The buyer gets "Pack running low" once per drop to 1 and "Pack expiring" once, 7 days before expiry.

**Independent Test**: quickstart.md S8 steps 1–2. Book down to 1 left and check one running-low email; adjust +1 and book again and check a second. Set expiry to 6.5 days and run the daily cron twice: one expiring email. The buyer, member, organizer and guest copies show only their allowed fields.

### Tests for User Story 8 ⚠️

- [X] T135 [P] [US8] Unit-test `toRecipientSessionPackView(sessionPack, recipientEmail, isOrganizer)` in `packages/emails/lib/sessionPackRecipientView.test.ts`. The buyer sees title, sessions left and manage URL; a member sees title and sessions left; organizers and guests see the title only (FR-037, A-6).
- [X] T136 [P] [US8] Add a unit test in `packages/lib/CalEventParser.sessionPack.test.ts` asserting that the `getRichDescription(evt)` output is identical with and without `evt.sessionPack` (A-10)
- [X] T137 [P] [US8] Unit-test the running-low and expiring guards in `packages/features/session-packs/services/SessionPackNotificationService.test.ts`:
  - `SessionPackPurchase.lowBalanceNotifiedAt` is set atomically, so the email is sent once and again only after the balance rises above 1
  - `SessionPackPurchase.expiryNotifiedAt` sends once
  - failures are logged and never thrown (FR-027)

### Implementation

- [X] T138 [US8] Add the optional `sessionPack?: { purchaseUid; title; buyerEmail; memberEmails; sessionsLeft; manageUrl }` to `CalendarEvent` in `packages/types/Calendar.d.ts` (contracts/emails-and-webhooks.md)
- [X] T139 [US8] Populate `evt.sessionPack` server-side for pack bookings, reschedules and cancellations:
  - in `packages/features/bookings/lib/service/RegularBookingService.ts` and the seat path `packages/features/bookings/lib/handleSeats/handleSeats.ts`
  - in `packages/features/bookings/lib/handleCancelBooking.ts`

  It must never be read by ICS, calendar adapters, `getRichDescription` or webhook builders. Because the manage token is stored only as a hash, `manageUrl` is set only when the request carries the clear token (Manage pack flow). Otherwise the buyer's booking email omits the link.

  Decision: rotating the link on every booking would break the buyer's existing link, so v1 does not do it. Record this in the PR.
- [X] T140 [P] [US8] Implement `toRecipientSessionPackView` in `packages/emails/lib/sessionPackRecipientView.ts`
- [X] T141 [P] [US8] Create the "Paid with pack" block in `packages/emails/src/components/PaidWithPackInfo.tsx`, with variants for scheduled and cancelled ("Session returned to {title} · {n} left")
- [X] T142 [US8] Render `PaidWithPackInfo` in place of the price block in `packages/emails/src/templates/BaseScheduledEmail.tsx` when a filtered pack view is passed
- [X] T143 [US8] Apply `toRecipientSessionPackView` before rendering in `packages/emails/templates/attendee-scheduled-email.ts` and `packages/emails/templates/organizer-scheduled-email.ts`, and check that the rescheduled, requested and cancelled subclasses inherit it, so the full object never reaches a template (FR-037)
- [X] T144 [P] [US8] Create the `PackRunningLowEmail` and `PackExpiringEmail` classes in `packages/emails/templates/pack-running-low-email.ts` and `packages/emails/templates/pack-expiring-email.ts`, and their templates in `packages/emails/src/templates/PackRunningLowEmail.tsx` and `packages/emails/src/templates/PackExpiringEmail.tsx`. Add the send functions to `packages/emails/session-pack-email-service.ts`.
- [X] T145 [US8] Add `notifyBalanceChanged(purchaseIds)` (running-low guard) and `sendExpiringNotices()` (cursor batches of 100, expiring in (now+6d, now+7d], with sessions left) to `packages/features/session-packs/services/SessionPackNotificationService.ts`. Call `notifyBalanceChanged` best-effort after attach in `packages/features/session-packs/services/SessionPackBookingService.ts`, and after returns or adjustments in `SessionPackRedemptionService.ts` and `SessionPackPurchaseService.ts`, which clears the flag when the balance rises above 1 (A-16).
- [X] T146 [US8] Add the expiring job to `apps/web/app/api/cron/session-packs-daily/route.ts` alongside the discard job, and return both counts (contracts/http-routes.md)
- [X] T147 [US8] Add the US8 email strings to `packages/i18n/locales/en/common.json`: "Paid with pack", sessions left, "Session returned to …", running low, expiring

**Checkpoint**: quickstart.md S8 steps 1–2 pass. All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Work that spans stories: E2E, flag-off behaviour, security checks and final validation.

- [X] T148 [P] Write the Playwright suite `apps/web/playwright/session-packs.e2e.ts` with `mock-payment-app`, covering US1 (create → buy → activate), US2 (book with pack), US3 (reschedule and cancel) and US5 (member booking) (research R-20). Ask before running full E2E suites.
- [X] T149 [P] Write the flag-off matrix integration test `packages/features/session-packs/booking/packFlagOff.integration-test.ts` (research R-15, A-20, quickstart S8 step 4):
  - sales, `lookup` and new pack bookings stop
  - returns, carry-over and the reconcile sweep keep working
  - `manage.get` is read-only
  - `holders.list` and `holders.get` still work
- [X] T150 [P] Add the webhook payload test in `packages/features/session-packs/booking/packWebhook.integration-test.ts`. It asserts that `BOOKING_CREATED` and `BOOKING_RESCHEDULED` carry `sessionPack.purchaseId` and no manage link, balance or buyer/member data (FR-041).
- [X] T151 Security review of new code under `packages/features/session-packs/`, `packages/trpc/server/routers/**/sessionPacks/` and `packages/app-store/_utils/payments/`. Check that:
  - `manageTokenHash` and `credential.key` are never selected into DTOs
  - every public procedure is rate limited
  - every refusal uses the single non-disclosing message (SC-005)
  - there is no `as any` and no `include`
- [X] T152 [P] Document the session-packs crons, the `CRON_API_KEY` requirement and the Unkey rate-limiting caveat in the self-hosting notes. Use the existing self-hosting docs page under `docs/` (plan "Risks").
- [X] T153 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/session-packs packages/app-store/_utils/payments packages/emails/lib`, then the integration suite (`VITEST_MODE=integration`). Confirm at least 80% coverage on `packages/features/session-packs`.
- [X] T154 Run the full quickstart.md validation (S1–S8) and tick its "Done when" list in `specs/001-session-packs/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup, and blocks every user story. T006–T016 (schema) come first. After T016, the helpers (T017–T021), DTOs (T022–T023), repositories (T024–T029) and router skeletons (T033–T035) can run in parallel.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. For its independent test, it needs a pack and an **Add holder** purchase, so it also uses the US1 pack/holder services and pages (T048, T050, T055, T058–T061). The two P1 stories together form the MVP.
- **US3 (Phase 5)**: Depends on US2, because it needs pack bookings and the redemption service from T075.
- **US4 (Phase 6)**: Depends on US1 (packs and the coverage service). The booking check of approval uses US2's `resolvePackForBooking`.
- **US5 (Phase 7)**: Depends on US1 (purchases and manage token). Member booking uses US2.
- **US6 (Phase 8)**: Depends on US1. Its "close prevents booking" check uses US2.
- **US7 (Phase 9)**: Depends on US2.
- **US8 (Phase 10)**: Depends on US2 (booking emails) and US1 (daily cron T067). The cancelled-email variant uses US3.
- **Polish (Phase 11)**: Depends on every story you plan to ship.

### User Story Dependency Graph

```text
Setup → Foundational ─┬─> US1 (P1) ─┬─> US2 (P1) ─┬─> US3 (P2)
                      │             │             ├─> US7 (P3)
                      │             │             └─> US8 (P3)
                      │             ├─> US4 (P2)
                      │             ├─> US5 (P2)
                      │             └─> US6 (P3)
                      └──────────────────────────────> Polish
```

### Within Each User Story

- Write tests first and check that they fail.
- Types and adapters come before services, services before tRPC procedures, and procedures before pages and components.
- Booking-flow edits to `RegularBookingService.ts` (T080, T082, T095, T133, T139) touch the same file. Do them in task order, never in parallel.
- `packages/i18n/locales/en/common.json` is shared. Each story's i18n task runs after that story's UI tasks.
- Commit after each task or logical group, using conventional commits (`feat(session-packs): …`).

### PR slicing (research R-21; under 500 lines and 10 code files each)

1. PR 1: T001–T016 (schema, migrations, flag)
2. PR 2: T017–T035 (helpers, DTOs, repositories, skeletons)
3. PR 3: T040–T043, T038
4. PR 4: T044–T047, T039
5. PR 5: T048–T061 minus the public pages
6. PR 6: T062–T069
7. PR 7: T070–T082
8. PR 8: T083–T091 and T134
9. PR 9: US3
10. PR 10: US5
11. PR 11: US6
12. PR 12: US8
13. PR 13: T148

US4 and US7 fold into the nearest PR by layer. Split further wherever a PR exceeds the limits.

### Parallel Opportunities

- **Setup**: T002–T005 run together.
- **Foundational**:
  - T015 runs alongside T014.
  - After T016: T017–T029 and T032–T035 (all [P]) run together.
  - T030 waits for T024–T029, and T031 waits for T027.
- **US1**: the tests T036–T039, the adapters T042–T045, and the UI pieces T057, T060, T061, T063 and T066.
- **US2**: tests T070–T072, and T074, T085, T086 and T089.
- **US3**: after T094, the cancellation hooks T097–T101 run in parallel (different files).
- **US4**: T105, T106 and T108.
- **US5**: T116, T118 and T121.
- **US8**: T135–T137, T140, T141 and T144.
- **Across teams**: once US2 lands, US3, US7 and US8 can run in parallel; once US1 lands, US4, US5 and US6 can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit-test SessionPackService in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit-test SessionPackPurchaseService in packages/features/session-packs/services/SessionPackPurchaseService.test.ts"
Task: "Unit-test mock + Stripe adapters in packages/app-store/{mock-payment-app,stripepayment}/lib/PackCheckoutService.test.ts"
Task: "Unit-test PayPal + HitPay adapters in packages/app-store/{paypal,hitpay}/lib/PackCheckoutService.test.ts"

# After T040–T041, all adapters together:
Task: "mock-payment-app PackCheckoutService in packages/app-store/mock-payment-app/lib/PackCheckoutService.ts"
Task: "Stripe PackCheckoutService in packages/app-store/stripepayment/lib/PackCheckoutService.ts"
Task: "PayPal PackCheckoutService in packages/app-store/paypal/lib/PackCheckoutService.ts"
Task: "HitPay PackCheckoutService in packages/app-store/hitpay/lib/PackCheckoutService.ts"
```

## Parallel Example: User Story 2

```bash
Task: "selectPurchaseOrder tests in packages/features/session-packs/lib/selectPurchaseOrder.test.ts"
Task: "SessionPackBookingService tests in packages/features/session-packs/services/SessionPackBookingService.test.ts"
Task: "SessionPackAccessService tests in packages/features/session-packs/services/SessionPackAccessService.test.ts"

# UI pieces in parallel once the store (T084) exists:
Task: "usePackAccessToken/useYourSessions hooks in apps/web/modules/session-packs/hooks/"
Task: "YourSessionsPanel + HaveAPackPrompt in apps/web/modules/session-packs/components/"
Task: "Hide price in apps/web/modules/bookings/components/event-meta/Details.tsx"
```

## Parallel Example: User Story 3

```bash
# After T094 (returnForBookings):
Task: "Return in packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts + lastAttendeeDeleteBooking.ts"
Task: "Return in packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts"
Task: "Return on reject in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts"
Task: "Return in packages/features/credentials/handleDeleteCredential.ts"
Task: "Seat reschedule redemption moves in packages/features/bookings/lib/handleSeats/reschedule/**"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). Get schema sign-off on PR 1.
2. Complete Phase 3 (US1). **Validate** with quickstart S1: packs can be sold, and holders added and listed.
3. Complete Phase 4 (US2). **Validate** with quickstart S2: booking with a pack, no overspend under concurrency.
4. **STOP.** US1 + US2 is the MVP for the 2027-02-22 beta behind the `session-packs` flag. The reconcile sweep (T103–T104, US3) is strongly recommended before real clients use it, because it is the safety net for missed returns and stale reservations.

### Incremental Delivery

1. Setup + Foundational → foundation ready (flag off, nothing visible).
2. US1 → sell packs → demo.
3. US2 → book with packs → MVP beta.
4. US3 → fair reschedule and cancel, plus the reconcile cron → required before GA (SC-004).
5. US4 and US5 → practice-wide packs and sharing (design partners).
6. US6, US7 and US8 → support tooling, recurring, notifications → GA in v6.5 (2027-04-12).
7. Polish → E2E, flag-off matrix, security review, quickstart sign-off.

### Parallel Team Strategy

1. The whole team does Setup + Foundational.
2. Developer A: US1, then US4 and US6. Developer B: the payment adapters (US1 T040–T047), then US5.
3. After US2 (Developer A or B): Developer C takes US3, Developer D takes US7 and US8.

---

## Notes

- [P] means different files and no dependency on an incomplete task. [USn] maps each task to spec.md for traceability.
- data-model.md is the canonical source for field constraints. Tasks cite `Entity.field` instead of restating the rules.
- Decisions taken while generating tasks, because nobody was available to ask:
  - **Tests are included.** Plan gate G14 and the repo coverage rule require them.
  - **The mock checkout is stateless** (T042): it encodes amount and currency in the external id.
  - **Managed-event and round-robin reassignment are covered by the reconciliation sweep**, with no explicit hook in v1 (Phase 5 note). Only personal event types can be covered.
  - **Pack-payment webhook and cancel hooks use an injectable registry** in app-store (T046, T102), so app-store never imports features.
  - **The buyer's booking email shows the Manage pack link only when the request carried the clear token** (T139), because only its hash is stored.
  - **The daily cron route is created in US1** for the discard job (FR-012), and US8 adds the expiring job to it.
- Every "best-effort" side effect (emails, push, low-balance notices) is wrapped in try/catch with `logger.error` and never blocks a booking (FR-027).
- Avoid parallel edits to `RegularBookingService.ts`, `schema.prisma`, `common.json` and `session-pack-email-service.ts`.

---

## Implementation Notes (speckit-implement)

Decisions made during implementation, without an available reviewer:

- **Manage token at activation.** Only the hash is stored, so checkout purchases get a fresh manage token when they activate, and the "Pack purchased" email carries it in clear text.
- **Reminder email links.** The running-low and expiring emails link to `/manage-pack?purchase={uid}`, a page that asks for a new link. They don't carry the manage link, because the clear token isn't stored.
- **Webhook data.** `CalendarEvent.sessionPack` is email-only.
  - `RegularBookingService` passes it to the email sends through an email-only copy of `evt`, so the shared `evt` used by calendars and webhooks never carries it.
  - `EventPayloadType` omits it and declares `sessionPack?: { purchaseId }`.
  - As a safety net, `sendPayload` reduces any pack data on an event payload to `{ purchaseId }`.
  - `CalendarEventSessionPack` uses the key `purchaseId` (the purchase uid), so the two shapes stay structurally compatible.
- **Optional dependency.** `sessionPackBookingService` is optional on `RegularBookingService` and `RecurringBookingService`. Callers outside the web booker (API v2, platform) keep their current behaviour, and `bookingCreateBodySchemaForApi` omits the pack fields (A-18).
- **Release on failure.** It is implemented as a per-request `PackBookingGuard` (`session-packs/booking/packBookingGuard.ts`). `RegularBookingService.runHandler` wraps the handler with it, and the guard releases only an owned, unattached reservation. A recurring series owns its reservation and releases whatever is unattached in a `finally`.
- **T098 (seat reschedules).** This is handled in `RegularBookingService` rather than in the reschedule files:
  - Before `handleSeats`, the USED redemption ids of the rescheduling seat are recorded.
  - When the attendee moves to another booking, the redemption's `bookingId` is re-synced from the attendee row.
  - When the attendee is deleted and recreated, the session is carried over by redemption id onto the new booking.
  - `lastAttendeeDeleteBooking` deliberately doesn't return sessions, because it only runs during seat reschedules.
- **`eventTypeHasPacks`.** Archived packs count, because their existing purchases are still spendable.
- **T113 (bookings-list badge data).** The projection lives in `viewer/bookings/get.handler.ts`, because the bookings list query is built with Kysely there, not in `BookingRepository`.
- **Cursor paging in the batch jobs.** The sweeps page with `id > cursor` instead of a Prisma cursor plus `skip: 1`. Processed rows leave the filter, and a cursor row that no longer matches would make `skip: 1` drop a real row at every page boundary.
- **T152 (self-hosting docs).** There is no self-hosting page under `docs/`, so the cron notes went into the README's deployment section.
- **T154 (validation).** The automated suites ran and pass:
  - unit tests
  - integration tests against Postgres, which check the balance invariant
  - the existing booking regression suites

  The manual browser walk-through of S1–S8 and the Playwright suite were not run here: E2E and full builds are "ask first" in CLAUDE.md. The integration tests cover the same scenarios at the service level.
- **T153.** `yarn type-check:ci --force` passes (9/9). The `@calcom/trpc` declaration build (`tsconfig.server.json`) now also excludes `*.integration-test.ts`, matching the existing `*.test.ts` exclusion. It resolves modules with `node` resolution and can't see the `@calcom/testing` subpath exports. Biome was run on changed files only rather than with `--write .`, to avoid reformatting unrelated files.
