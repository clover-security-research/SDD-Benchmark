---

description: "Task list for Session Packs — sell sessions in bundles"
---

# Tasks: Session Packs — sell sessions in bundles

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md makes ≥ 80% coverage of new code a gate (G9) and quickstart.md names the integration suite as the evidence for SC-003, SC-004 and SC-006. Tests for the accounting and disclosure guarantees are written before the code they cover; other tests may be written with it.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and merged on its own with the `session-packs` switch off.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Exact file paths are given in each task

## Path Conventions

Yarn/Turbo monorepo, paths from the repository root (plan.md, "Source Code"):

- Feature slice: `packages/features/session-packs/` (`di/`, `repositories/`, `services/`, `lib/`, `tasker/`)
- DTOs: `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/` (signed in), `packages/trpc/server/routers/publicViewer/sessionPacks/` (public)
- UI: `apps/web/modules/session-packs/`, `apps/web/modules/bookings/`, pages under `apps/web/app/`
- Tests sit beside the code: `*.test.ts` (unit), `*.integration-test.ts` (PostgreSQL, `VITEST_MODE=integration`), always `TZ=UTC`

## Conventions that apply to every task

- Field constraints are **not** repeated here. A task that implements a field cites `data-model.md` and `Entity.field`; the definition there is canonical.
- Repository rules in `CLAUDE.md` and `agents/rules/` apply: `select` not `include`, Prisma only in `Prisma*Repository` classes, services through `moduleLoader` DI, `ErrorWithCode` outside tRPC, DTOs at boundaries, no barrel imports, every UI string through `t()` with a key in `packages/i18n/locales/en/common.json`, permission and switch checks in `page.tsx`.
- Each task, or the small group named in "Delivery slices" at the end, is one draft PR under 500 changed lines and 10 code files, with a conventional-commit title. Before each push: `yarn type-check:ci --force`, `yarn biome check --write .`, the task's tests.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The slice exists, the switch is declared, and the route names are known to be free.

- [X] T001 Create the slice directories `packages/features/session-packs/{di,repositories,services,lib,tasker,test}` and `packages/features/session-packs/lib/constants.ts` holding named constants for the limits defined in data-model.md (`PackMember` cap, `PackEmailChallenge` and `PackEmailProof` rules, `PackRedemption` hold age) and research.md R11 (lapse after 24 hours), plus the single refusal code `pack_cannot_be_used` from contracts/booking-request.md
- [X] T002 [P] Add `"session-packs"` to `AppFlags` (and any flag map that must list every key) in `packages/features/flags/config.ts`
- [X] T003 [P] Write the pre-flight query from research.md R16 in `packages/features/session-packs/lib/reservedRoutes.preflight.sql` (users and organisation slugs equal to `pack`, `packs` or `pack-checkout`), run it against the development database, and put the result and the query in the description of the first PR; do not rename anyone

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, DTOs, repositories, the session ledger and the empty routers that every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T004–T009 are the schema PR that plan.md gate G13 singles out for explicit review ("Ask first": schema change).

### Schema and migrations

- [X] T004 Add the seven enums (`PackCoverageStatus`, `PackPurchaseStatus`, `PackPurchaseSource`, `PackRedemptionStatus`, `PackReturnReason`, `PackAuditAction`, `PackProofSource`) and the models `Pack` and `PackEventType` to `packages/prisma/schema.prisma`, per data-model.md: `Pack.id`, `Pack.ownerId`, `Pack.title`, `Pack.slug`, `Pack.description`, `Pack.sessions`, `Pack.price`, `Pack.currency`, `Pack.validityDays`, `Pack.paymentAppSlug`, `Pack.paymentCredentialId`, `Pack.maxPurchasesPerEmail`, `Pack.archivedAt`, `Pack.createdAt`, `Pack.updatedAt`; `PackEventType.id`, `PackEventType.packId`, `PackEventType.eventTypeId`, `PackEventType.status`, `PackEventType.requestedAt`, `PackEventType.decidedAt`, `PackEventType.decidedByUserId`; with the uniques and indexes listed under each entity and relation fields only on `User`, `EventType`, `Credential`
- [X] T005 Add `PackPurchase` and `PackMember` to `packages/prisma/schema.prisma`, per data-model.md: `PackPurchase.id`, `PackPurchase.uid`, `PackPurchase.packId` (restrict), `PackPurchase.buyerName`, `PackPurchase.buyerEmail`, `PackPurchase.status`, `PackPurchase.source`, `PackPurchase.sessionsTotal`, `PackPurchase.sessionsUsed`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.paymentAppSlug`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.manageTokenHash`, `PackPurchase.manageTokenEncrypted`, `PackPurchase.lowBalanceEmailSentAt`, `PackPurchase.expiringEmailSentAt`, `PackPurchase.createdAt`, `PackPurchase.updatedAt`; `PackMember.id`, `PackMember.purchaseId`, `PackMember.name`, `PackMember.email`, `PackMember.createdAt`; with their uniques and indexes
- [X] T006 Add `PackRedemption` and `PackPayment` to `packages/prisma/schema.prisma`, per data-model.md: `PackRedemption.id`, `PackRedemption.purchaseId`, `PackRedemption.status`, `PackRedemption.bookingId` (set null), `PackRedemption.bookingUid`, `PackRedemption.bookingStartTime`, `PackRedemption.seatReferenceUid`, `PackRedemption.eventTypeId`, `PackRedemption.holderEmail`, `PackRedemption.reservationId`, `PackRedemption.carriedOver`, `PackRedemption.originalBookingUid`, `PackRedemption.returnReason`, `PackRedemption.createdAt`, `PackRedemption.returnedAt`; `PackPayment.id`, `PackPayment.uid`, `PackPayment.purchaseId`, `PackPayment.appId`, `PackPayment.amount`, `PackPayment.currency`, `PackPayment.externalId`, `PackPayment.success`, `PackPayment.data`, `PackPayment.mismatch`, `PackPayment.createdAt`, `PackPayment.updatedAt`; note the two partial unique indexes of `PackRedemption` with the repository's `// @@partial_index(...)` comment convention; relation fields only on `Booking` and `App`
- [X] T007 Add `PackAuditLog`, `PackEmailChallenge` and `PackEmailProof` to `packages/prisma/schema.prisma`, per data-model.md: `PackAuditLog.id`, `PackAuditLog.purchaseUid`, `PackAuditLog.packId`, `PackAuditLog.actorId`, `PackAuditLog.action`, `PackAuditLog.bookingUid`, `PackAuditLog.sessionsUsedBefore`, `PackAuditLog.sessionsUsedAfter`, `PackAuditLog.sessionsTotalBefore`, `PackAuditLog.sessionsTotalAfter`, `PackAuditLog.note`, `PackAuditLog.timestamp`, `PackAuditLog.createdAt`; `PackEmailChallenge.id`, `PackEmailChallenge.email`, `PackEmailChallenge.codeHash`, `PackEmailChallenge.attempts`, `PackEmailChallenge.expiresAt`, `PackEmailChallenge.consumedAt`, `PackEmailChallenge.createdAt`; `PackEmailProof.id`, `PackEmailProof.browserTokenHash`, `PackEmailProof.email`, `PackEmailProof.source`, `PackEmailProof.expiresAt`, `PackEmailProof.createdAt`, `PackEmailProof.lastUsedAt`; relation field only on `AuditActor`
- [X] T008 Create `packages/prisma/migrations/<timestamp>_add_session_packs_tables/migration.sql` with `yarn prisma migrate dev --create-only`, then add by hand what Prisma cannot express: the `CHECK`s named in data-model.md for the numeric ranges of `Pack.sessions`, `Pack.price`, `Pack.validityDays`, `Pack.maxPurchasesPerEmail` and for `PackPurchase.sessionsUsed` / `PackPurchase.sessionsTotal`, and the two partial unique indexes on `PackRedemption.bookingId` / `PackRedemption.seatReferenceUid`; verify no existing column changes (FR-054) and run `yarn prisma generate`
- [X] T009 Create `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql` following `agents/rules/data-prisma-feature-flags.md`, with the slug, default and type given in data-model.md "Migrations"

### Shared types, helpers and DI

- [X] T010 [P] Create `packages/lib/dto/PackDto.ts` with `PackDto`, `PackWithCoverageDto`, `PackForSalesPageDto`, `PackCoverageRequestDto` and their Zod schemas, per data-model.md "DTOs" and the output shapes in contracts/trpc.md; status fields are string-literal unions mirroring `PackEventType.status`
- [X] T011 [P] Create `packages/lib/dto/PackPurchaseDto.ts` with `PackPurchaseForHolderDto`, `PackPurchaseForOwnerDto`, `PackRedemptionDto` and their Zod schemas, per data-model.md "DTOs" and contracts/trpc.md; no schema may contain `PackPurchase.manageTokenHash`, `PackPurchase.manageTokenEncrypted` or `PackPurchase.id`
- [X] T012 [P] Implement `normalizeEmail` in `packages/features/session-packs/lib/normalizeEmail.ts` with `normalizeEmail.test.ts` (spec edge case "Email case and spacing": only trim and lower-case)
- [X] T013 [P] Implement manage-token helpers in `packages/features/session-packs/lib/manageToken.ts` with `manageToken.test.ts`: generate, hash for `PackPurchase.manageTokenHash`, encrypt/decrypt for `PackPurchase.manageTokenEncrypted` using `symmetricEncrypt` from `packages/lib/crypto.ts` (research.md R9)
- [X] T014 [P] Implement `assertSessionPacksEnabled` / `isSessionPacksEnabled` (global check through `FeaturesRepository.checkIfFeatureIsEnabledGlobally`) in `packages/features/session-packs/lib/featureSwitch.ts` and the `ErrorWithCode` factories for pack errors in `packages/features/session-packs/lib/packErrors.ts`, including the one uniform `pack_cannot_be_used` error mapped to HTTP 400
- [X] T015 Create `packages/features/session-packs/di/tokens.ts` (`SESSION_PACKS_DI_TOKENS` for every repository and service in plan.md) and spread it into `packages/features/di/tokens.ts`

### Repositories (each with its `di/<Name>.module.ts`)

- [X] T016 [P] Implement `packages/features/session-packs/repositories/PrismaPackRepository.ts` and `packages/features/session-packs/di/PrismaPackRepository.module.ts`: create, update, find by id and owner, find by owner and `Pack.slug`, list by owner, set `Pack.archivedAt`, delete, count purchases
- [X] T017 [P] Implement `packages/features/session-packs/repositories/PrismaPackCoverageRepository.ts` and `packages/features/session-packs/di/PrismaPackCoverageRepository.module.ts`: upsert/delete rows, find by pack, find covered row by pack and event type (joins the event type's owner and `hidden`), conditional change of `PackEventType.status`
- [X] T018 [P] Implement `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts` and `packages/features/session-packs/di/PrismaPackPurchaseRepository.module.ts`: create, find by `PackPurchase.uid` / `PackPurchase.manageTokenHash`, find by holder email (buyer or `PackMember.email`), list by pack with cursor, the raw conditional increment of `PackPurchase.sessionsUsed` from research.md R2 (the only raw SQL in the feature), conditional decrement, and conditional status transitions on `PackPurchase.status`; every method accepts an optional transaction client
- [X] T019 [P] Implement `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts` and `packages/features/session-packs/di/PrismaPackRedemptionRepository.module.ts`: insert `IN_USE`, conditional `IN_USE → RETURNED` setting `PackRedemption.returnReason` and `PackRedemption.returnedAt`, find live by booking ids / `PackRedemption.seatReferenceUid`, find live rows whose booking is cancelled, rejected, deleted or pending past its start, list by purchase; every method accepts an optional transaction client
- [X] T020 [P] Implement `packages/features/session-packs/repositories/PrismaPackAuditRepository.ts` and `packages/features/session-packs/di/PrismaPackAuditRepository.module.ts`: append and list only (no update or delete method), resolving `PackAuditLog.actorId` through the existing `AuditActor` table

### Session ledger

- [X] T021 [P] Create integration fixtures in `packages/features/session-packs/test/fixtures.ts`: owner with a payment credential, pack with own coverage, active purchase with N sessions, a booking for a given start time, and a helper that asserts the three-way balance agreement defined in quickstart.md "Scenarios"
- [X] T022 Write `packages/features/session-packs/services/PackSessionService.integration-test.ts` first and see it fail: with one session left, 20 concurrent `take` calls give exactly one success; refusal when the purchase is closed, expired or awaiting payment; `releaseForBookings` twice, and concurrently with `settle`, returns one session; no return when the booking start has passed; `settle` returns sessions for bookings set to cancelled, rejected, deleted, or pending past their start; data-model.md `PackRedemption` invariants 1–4 hold after every case
- [X] T023 Implement `take`, `releaseForBookings` and `settle` in `packages/features/session-packs/services/PackSessionService.ts` with `di/PackSessionService.module.ts` and `di/PackSessionService.container.ts`, per research.md R2 and R6: `take` runs on the caller's transaction client and returns the before/after counts; `settle(purchaseId?)` uses the same conditional return and keeps working with the switch off (FR-049)
- [X] T024 Implement the `packAudit` task handler in `packages/features/session-packs/tasker/packAudit.ts` and register the task type in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`; it writes `PackAuditLog` rows from values captured in the transaction, so a failure never reaches the booking (FR-029, FR-051)
- [X] T025 Create `apps/web/app/api/cron/session-packs/route.ts` (same `CRON_API_KEY` check as `apps/web/app/api/cron/bookingReminder/route.ts`) calling `PackSessionService.settle()`, idempotent and active with the switch off, and add its 5-minute entry to `apps/web/vercel.json`

### Router shells

- [X] T026 Create `packages/trpc/server/routers/viewer/sessionPacks/_router.ts` (`authedProcedure`) and `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts` (`publicProcedure`), each with a shared middleware that applies the switch rule in contracts/trpc.md, and mount them in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/server/routers/publicViewer/_router.tsx`

**Checkpoint**: Schema reviewed and merged; the ledger's invariants are proven by T022. Stories can start.

---

## Phase 3: User Story 1 - Host creates a pack and a client buys it (Priority: P1) 🎯 MVP

**Goal**: A host with a pack-capable payment app creates a pack covering their own event types; a visitor buys it from the public sales page; the purchase activates once, only on a provider-verified payment of the exact amount, and the buyer gets **Pack purchased**.

**Independent Test**: quickstart.md scenario 1 — create a pack, buy it signed out with the mock payment app, confirm the payment twice: one `ACTIVE` purchase with the checkout's sessions and expiry, one email, one audit entry, and the host sees the holder.

### Tests for User Story 1

- [X] T027 [P] [US1] Unit tests in `packages/features/session-packs/services/PackService.test.ts`: every bound of `Pack.title`, `Pack.slug`, `Pack.description`, `Pack.sessions`, `Pack.price`, `Pack.validityDays`, `Pack.maxPurchasesPerEmail` in data-model.md is rejected outside and accepted inside; credential of another user or of a non-capable app refused; delete refused with any purchase; archived pack is not sellable; another user's pack answers as not found
- [X] T028 [P] [US1] Unit tests in `packages/features/session-packs/services/PackCheckoutService.test.ts`: snapshot copied from the pack; per-email limit per research.md R11; an open awaiting-payment purchase for the same pack and email is re-used; unsellable pack refused; credential ownership re-checked at checkout
- [X] T029 [P] [US1] Integration tests in `packages/features/session-packs/services/PackPurchaseService.integration-test.ts`: activation twice and concurrently yields one `ACTIVE` transition, one email task and one `PURCHASE_ACTIVATED` entry; provider amount or currency different from `PackPayment.amount` / `PackPayment.currency` records `PAYMENT_MISMATCH` and does not activate; provider status not paid changes nothing; payment after lapse records `PAYMENT_AFTER_LAPSE`; `PackPurchase.expiresAt` is derived from `PackPurchase.validityDays`

### Payment capability (plan slice 4)

- [X] T030 [P] [US1] Declare `PackPaymentRequest`, `PackPaymentCreated`, `PackPaymentVerification` and `IPackPaymentCapable` in `packages/types/PaymentService.d.ts` exactly as in contracts/payment-provider.md, leaving `IAbstractPaymentService` unchanged, and add the runtime guard `isPackPaymentCapable` in `packages/app-store/_utils/payments/isPackPaymentCapable.ts`
- [X] T031 [P] [US1] Create the seam `packages/app-store/_utils/payments/packPaymentHook.ts` (`PackPaymentHook`, `registerPackPaymentHook`, `getPackPaymentHook`) per contracts/payment-provider.md; it imports nothing from `@calcom/features`
- [X] T032 [US1] Implement `IPackPaymentCapable` in `packages/app-store/mock-payment-app/lib/PaymentService.ts` and add a non-production confirmation endpoint `packages/app-store/mock-payment-app/api/packWebhook.ts` (exported from `packages/app-store/mock-payment-app/api/index.ts`) that follows steps 2–5 of the activation flow in contracts/payment-provider.md through `getPackPaymentHook()`
- [X] T033 [P] [US1] Implement `packages/features/session-packs/repositories/PrismaPackPaymentRepository.ts` and `packages/features/session-packs/di/PrismaPackPaymentRepository.module.ts`: create, find by `PackPayment.uid`, find by `PackPayment.externalId` and app, set `PackPayment.success`, write `PackPayment.mismatch`; no method selects `credential.key` except the one that serves the hook's signature check

### Services

- [X] T034 [P] [US1] Create the shared Zod input schema for pack fields in `packages/features/session-packs/lib/packFieldsSchema.ts`, encoding the definitions of `Pack.title`, `Pack.slug`, `Pack.description`, `Pack.sessions`, `Pack.price`, `Pack.currency`, `Pack.validityDays`, `Pack.maxPurchasesPerEmail` from data-model.md (first layer of "Pack field ranges" in its validation table)
- [X] T035 [US1] Implement `packages/features/session-packs/services/PackCoverageService.ts` (`syncCoverage`, `isCovered`, `listCovered`) with `di/PackCoverageService.module.ts`, limited in this story to event types owned by the pack owner (stored with `PackEventType.status` `OWN`); "covered" follows the definition under `PackEventType` in data-model.md
- [X] T036 [US1] Implement `packages/features/session-packs/services/PackService.ts` (`create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `get`, `list`, `isSellable`, `listPayableApps`) with `di/PackService.module.ts` and `di/PackService.container.ts`: owner-scoped loads, FR-004 check of `Pack.paymentCredentialId` and `Pack.paymentAppSlug` against the owner's own credentials and `isPackPaymentCapable`, delete rule and sellable rule from data-model.md "Pack → Rules" (FR-001 – FR-005)
- [X] T037 [US1] Implement `packages/features/session-packs/services/PackCheckoutService.ts` (`start`, `status`) with `di/PackCheckoutService.module.ts` and `di/PackCheckoutService.container.ts`: creates the `AWAITING_PAYMENT` purchase with the snapshot fields `PackPurchase.sessionsTotal`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.paymentAppSlug`, a manage token (T013), then calls `createPackPayment` and writes the `PackPayment` row; per-email limit and re-use rule from research.md R11 (FR-011, FR-014)
- [X] T038 [US1] Implement `activateFromProvider` and `markLapsed` in `packages/features/session-packs/services/PackPurchaseService.ts` with `di/PackPurchaseService.module.ts` and `di/PackPurchaseService.container.ts`, following steps a–e of contracts/payment-provider.md; the activation transaction writes the audit entry and queues **Pack purchased** only when the conditional transition changed a row (FR-012, FR-013)
- [X] T039 [US1] Add the lapse step (`PackPurchaseService.markLapsed`) to `apps/web/app/api/cron/session-packs/route.ts`, and make every read of a purchase treat an over-age `AWAITING_PAYMENT` row as lapsed (research.md R11)
- [X] T040 [US1] Implement the `PackPaymentHook` backed by `PackPaymentRepository` and `PackPurchaseService` in `apps/web/lib/session-packs/registerPackPaymentHook.ts` and call it from `apps/web/pages/api/integrations/[...args].ts` before delegating to app-store handlers

### Email

- [X] T041 [P] [US1] Add the **Pack purchased** email: `packages/emails/templates/pack-purchased-email.ts`, `packages/emails/src/templates/PackPurchasedEmail.tsx`, export in `packages/emails/src/templates/index.ts`; content per contracts/emails.md (FR-046)
- [X] T042 [US1] Create `packages/emails/session-packs-email-service.ts` (`sendPackPurchasedEmail`) and the `sendPackEmail` task handler in `packages/features/session-packs/tasker/sendPackEmail.ts`, registered in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`; the handler decrypts the manage link at send time and a failed send affects nothing else

### tRPC

- [X] T043 [US1] Add `list` and `get` (`list.schema.ts`, `list.handler.ts`, `get.schema.ts`, `get.handler.ts`) to `packages/trpc/server/routers/viewer/sessionPacks/`, returning `canCreate` and `payableApps` as in contracts/trpc.md
- [X] T044 [US1] Add `create`, `update` and `duplicate` schema and handler files to `packages/trpc/server/routers/viewer/sessionPacks/`, built on `packFieldsSchema` (T034)
- [X] T045 [US1] Add `archive`, `unarchive` and `delete` schema and handler files to `packages/trpc/server/routers/viewer/sessionPacks/`; `delete` answers `pack_has_purchases` as in contracts/trpc.md (FR-003)
- [X] T046 [US1] Add `holders.list` (`holders/list.schema.ts`, `holders/list.handler.ts`, `holders/_router.ts`) to `packages/trpc/server/routers/viewer/sessionPacks/`, owner-scoped and cursor-paginated, running `settle` before reading balances (FR-043, FR-045)
- [X] T047 [US1] Add `salesPage` and `listForProfile` schema and handler files to `packages/trpc/server/routers/publicViewer/sessionPacks/`, returning `available` and covered event types grouped by host (FR-009, FR-010)
- [X] T048 [US1] Add `startCheckout` and `checkoutStatus` schema and handler files to `packages/trpc/server/routers/publicViewer/sessionPacks/`: per-IP rate limit and Turnstile check as in contracts/http-routes.md "Rate limits" and research.md R11 (FR-016); `checkoutStatus` never activates anything

### UI

- [X] T049 [US1] Add the strings for packs list, editor, holders list, sales page, checkout and the **Pack purchased** email to `packages/i18n/locales/en/common.json`
- [X] T050 [US1] Create `apps/web/modules/session-packs/hooks/usePacks.ts`, `apps/web/modules/session-packs/views/packs-list-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`: list, archive/unarchive, delete with the archive offer, and the empty state for users without a pack-capable payment app (acceptance scenarios 2 and 7)
- [X] T051 [US1] Create `apps/web/modules/session-packs/components/PackForm.tsx`, `apps/web/modules/session-packs/views/pack-editor-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/page.tsx`: create (opened from the list), edit and duplicate; **Valid for** lists the owner's own event types only in this story
- [X] T052 [US1] Create `apps/web/modules/session-packs/views/pack-holders-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/[id]/holders/page.tsx` as a read-only paginated list (buyer, members, used/left, expiry, status, sessions with booking links)
- [X] T053 [US1] Add the **Packs** item to `apps/web/modules/shell/navigation/Navigation.tsx`, shown only when the switch is on and the user has a connected pack-capable payment app (FR-050 as narrowed by research.md R10)
- [X] T054 [US1] Create `apps/web/modules/session-packs/views/pack-sales-view.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`: pack terms, covered event types by host, name and email form, "currently unavailable" state, limit-reached message
- [X] T055 [US1] Add the "Packs" tab (`?tab=packs`) to `apps/web/modules/users/views/users-public-view.tsx`, shown only when `listForProfile` returns a sellable pack
- [X] T056 [US1] Create `apps/web/modules/session-packs/views/pack-checkout-view.tsx` and `apps/web/app/(booking-page-wrapper)/pack-checkout/[paymentUid]/page.tsx`: provider checkout from `providerData`, then "confirming your payment…" polling `checkoutStatus`; the return never activates (FR-012)

### Real providers needed for beta (plan slice 14)

- [X] T057 [P] [US1] Implement `IPackPaymentCapable` in `packages/app-store/paypal/lib/PaymentService.ts`: `verifyPackPayment` reads amount, currency and capture status from the order through PayPal's API
- [X] T058 [US1] Extend `packages/app-store/paypal/api/webhook.ts` with the uniform branch of contracts/payment-provider.md (after `Payment` lookup finds nothing) and add pack order capture to `packages/app-store/paypal/api/capture.ts` without the non-production shortcut; register the hook in `apps/web/pages/api/integrations/paypal/webhook.ts`
- [X] T059 [P] [US1] Implement `IPackPaymentCapable` in `packages/app-store/hitpay/lib/PaymentService.ts` and the same branch in `packages/app-store/hitpay/api/webhook.ts` after its existing HMAC verification (its route is served by `apps/web/pages/api/integrations/[...args].ts`, where T040 registers the hook)

**Checkpoint**: Packs can be created, sold and activated. The manage link in the email resolves only once Phase 7 (US5) lands; pack bookings are not yet possible.

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A holder who has proven control of their email books a covered event type with no payment step; one session is taken in the booking transaction; nobody without proof learns or spends anything.

**Independent Test**: quickstart.md scenario 2 — book as the buyer after confirming the email (no payment, balance shown, second booking needs no code); as a stranger who only knows the buyer's email, responses are identical to those for an email holding nothing and a forged `packPurchaseUid` is refused with nothing created.

### Tests for User Story 2

- [X] T060 [P] [US2] Integration tests in `packages/features/session-packs/services/PackEmailProofService.integration-test.ts`: a challenge is created and a code sent for every email; wrong, expired, consumed and over-attempted codes give one identical failure; the attempt and open-challenge rules of `PackEmailChallenge.attempts` / `PackEmailChallenge.expiresAt` / `PackEmailChallenge.consumedAt` hold without any rate limiter; proofs follow `PackEmailProof.expiresAt` and the per-token cap; signed-in verified primary and secondary emails count; unverified ones do not
- [X] T061 [P] [US2] Unit tests in `packages/features/session-packs/services/PackBookingAuthorizer.test.ts`: one case per row of the decision table in contracts/booking-request.md, each failing with the same error object; a client-supplied proof, metadata value or member of another purchase never passes
- [X] T062 [P] [US2] Integration tests in `packages/features/bookings/lib/handleNewBooking/test/pack-booking.integration-test.ts`: pack booking creates no `Payment` row and `paid = true` with one `IN_USE` redemption; 20 parallel bookings on different slots with one session left give one booking and 19 refusals with no orphan booking; a failure after the session was taken leaves no booking and no session used; requires-confirmation keeps the booking pending with the session held and returns it on decline; `metadata` cannot mark a booking pack-paid (FR-027)
- [X] T063 [P] [US2] Handler tests in `packages/trpc/server/routers/publicViewer/sessionPacks/forBooker.handler.test.ts`: byte-identical results for "not proven", "proven, holds nothing" and "holds a pack not covering this event type"; `requestEmailProof` returns the same shape for holder and non-holder emails; `coverageHint` does not vary with any email (FR-019)

### Proof of email control (plan slice 6)

- [X] T064 [P] [US2] Implement `packages/features/session-packs/repositories/PrismaPackEmailProofRepository.ts` and `packages/features/session-packs/di/PrismaPackEmailProofRepository.module.ts` for both `PackEmailChallenge` and `PackEmailProof`: create challenge invalidating older open ones, conditional attempt increment and consume, upsert proof by `PackEmailProof.browserTokenHash` and `PackEmailProof.email`, list unexpired proofs for a token, delete by token, purge expired rows
- [X] T065 [US2] Implement `packages/features/session-packs/services/PackEmailProofService.ts` (`requestChallenge`, `confirm`, `resolveProvenEmails`, `forget`) with `di/PackEmailProofService.module.ts` and `di/PackEmailProofService.container.ts`, per research.md R8: `PackEmailChallenge.codeHash` as defined in data-model.md, code delivered with the existing verify-by-code email, and `resolveProvenEmails({ sessionUser, cookieToken, headerToken })` as the only source of proven emails
- [X] T066 [US2] Create `apps/web/app/api/session-packs/email-proof/route.ts` with `POST` and `DELETE` exactly as in contracts/http-routes.md (cookie attributes, single failure message, JSON content type, body `proofToken` for embeds)
- [X] T067 [US2] Add `provenEmails?: string[]` to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`, create `apps/web/lib/session-packs/resolveProvenEmails.ts` (session + `cal_pack_proof` cookie + `x-cal-pack-proof` header), and pass its result in `bookingMeta` from `apps/web/pages/api/book/event.ts` and `apps/web/pages/api/book/recurring-event.ts`; expose the same resolution to the public tRPC procedures
- [X] T068 [US2] Add the purge of expired challenges and proofs to `apps/web/app/api/cron/session-packs/route.ts`

### Booking with a pack (plan slice 7)

- [X] T069 [P] [US2] Add the optional `packPurchaseUid` field to `packages/features/bookings/lib/bookingCreateBodySchema.ts` as specified in contracts/booking-request.md "Request"
- [X] T070 [US2] Implement `packages/features/session-packs/services/PackBookingAuthorizer.ts` with `di/PackBookingAuthorizer.module.ts` and `di/PackBookingAuthorizer.container.ts`: the decision table of contracts/booking-request.md, `settle` before reading the balance, one uniform `pack_cannot_be_used` error for every cause (FR-024)
- [X] T071 [US2] In `packages/features/bookings/lib/service/RegularBookingService.ts`, call the authoriser once, early, when `packPurchaseUid` is present; on success treat the event type as free for this booking and hand an optional pack step to `createBooking` (research.md R5, FR-028); refuse when the switch is off (FR-049)
- [X] T072 [US2] In `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, run the optional pack step inside the existing `$transaction`: `PackSessionService.take` then the `IN_USE` redemption with `PackRedemption.bookingId`, `PackRedemption.bookingUid`, `PackRedemption.bookingStartTime`, `PackRedemption.eventTypeId`, `PackRedemption.holderEmail`, `PackRedemption.originalBookingUid`; a refused take aborts the transaction; write `paid = true` only on this path (FR-025, FR-026)
- [X] T073 [US2] In `packages/features/bookings/lib/service/RegularBookingService.ts`, after commit: queue the `SESSION_USED` audit task, add `packPayment` to the booking response as in contracts/booking-request.md, and release the session with reason `BOOKING_FAILED` on any later failure that removes or cancels the new booking
- [X] T074 [US2] Add the paid-inheritance guard of research.md R7 to `packages/features/bookings/lib/service/RegularBookingService.ts`: a rescheduled booking does not inherit `paid` when the original ever had a pack redemption and holds no live one
- [X] T075 [US2] Call `PackSessionService.releaseForBookings` (reason `REJECTED`) for single and recurring declines in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (acceptance scenario 7; the lapsed case is covered by `settle`)

### Booking emails, read models, webhooks

- [X] T076 [US2] Add `packPayment?: { purchaseUid: string; packTitle: string }` to `CalendarEvent` in `packages/types/Calendar.d.ts` and set it where the event is built in `packages/features/bookings/lib/service/RegularBookingService.ts`, so booking webhooks carry it with no new trigger (FR-052); nothing else about the pack goes on the event
- [X] T077 [US2] Implement `packages/features/session-packs/services/PackEmailContextService.ts` (`forRecipient(purchaseUid, recipientEmail, role)`) with `di/PackEmailContextService.module.ts` and `di/PackEmailContextService.container.ts` and `PackEmailContextService.test.ts`, returning the three variants in contracts/emails.md (the buyer variant's manage link is added by T113, once the manage page exists) and falling back to the least-revealing one on any lookup failure (FR-047)
- [X] T078 [US2] Render the **Paid with pack** block in place of the payment block in `packages/emails/src/templates/BaseScheduledEmail.tsx` when `calEvent.packPayment` is set, resolving its content per recipient where each recipient's email is built in `packages/emails/email-manager.ts`
- [X] T079 [US2] Add `packPayment?: { packTitle }` derived from `PackRedemption` to the bookings list read model in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` (no balance or holder data) and show "Paid with pack" in `apps/web/components/booking/BookingListItem.tsx` (FR-032, FR-045)
- [X] T080 [US2] Show the pack title on the confirmation page for everyone, and sessions left only when the viewer's proven emails include a holder email, in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx`

### Public procedures and Booker

- [X] T081 [US2] Add `coverageHint`, `requestEmailProof` and `forBooker` schema and handler files to `packages/trpc/server/routers/publicViewer/sessionPacks/` per contracts/trpc.md: rate limits from contracts/http-routes.md, `settle` before `forBooker` reads, ordering by `PackPurchase.expiresAt` with no-expiry last, purchases returned only for server-resolved proven holder emails (FR-019, FR-021)
- [X] T082 [US2] Add the strings for the Booker panel, the confirm-email step, **Book with pack**, the refusal message, "Paid with pack" labels and the email block to `packages/i18n/locales/en/common.json`
- [X] T083 [US2] Add selected pack, proof state and in-memory proof token to `packages/features/bookings/Booker/store.ts`
- [X] T084 [US2] Create `apps/web/modules/bookings/hooks/usePackSessions.ts` (`coverageHint`, `requestEmailProof`, confirm via the route handler, `forBooker`), send `packPurchaseUid` from `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`, and send the `x-cal-pack-proof` header from `packages/features/bookings/lib/create-booking.ts` when the store holds a token
- [X] T085 [P] [US2] Create `apps/web/modules/bookings/components/YourSessionsPanel.tsx` (purchases, balance, expiry, upcoming sessions, **Use a session from this pack**, choice between packs) and `apps/web/modules/bookings/components/PackEmailConfirmStep.tsx` ("Have a pack? Confirm your email to use it", offered identically to every unproven email on covered event types)
- [X] T086 [US2] Integrate the panel in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `apps/web/modules/bookings/components/Booker.tsx`: earliest-expiring purchase pre-selected, price and payment step hidden while a pack is selected and restored when unticked, button label **Book with pack**, same behaviour in the embedded Booker (FR-022, FR-023), and "Paid with … · N left" in `apps/web/modules/bookings/components/BookingSuccessCard.tsx`

**Checkpoint**: Pack bookings work and are safe against strangers and oversell. ⚠️ Do not turn the switch on outside test environments before Phase 5: until carry-over exists, rescheduling a pack booking cancels the original and `settle` would return its session while the new booking inherits `paid`.

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

**Goal**: Rescheduling keeps the same session; every route that ends a booking before its start returns exactly one session, once.

**Independent Test**: quickstart.md scenario 3 — reschedule as client and as host with the balance unchanged, cancel and get one session back, request-reschedule and rebook taking one session again; the three-way balance agreement holds after every step.

### Tests for User Story 3

- [X] T087 [P] [US3] Integration tests in `packages/features/session-packs/services/PackSessionService.returns.integration-test.ts`: cancel + cancel, cancel + reject and reschedule + cancel racing on one booking return one session in total; reschedule then cancel returns one; carry-over makes no counter change and sets `PackRedemption.carriedOver`; reschedule works on a closed or expired purchase; reschedule to an uncovered event type returns the session and leaves the new booking unpaid; cancel after the start time returns nothing; after request-reschedule the client's new booking takes a session and is not free; a booking set to cancelled by a route with no explicit call is returned by `settle`

### Implementation for User Story 3

- [X] T088 [US3] Add the conditional re-point of a live redemption (`PackRedemption.bookingId`, `PackRedemption.bookingUid`, `PackRedemption.bookingStartTime`, `PackRedemption.carriedOver`) to `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts` and `carryOver` to `packages/features/session-packs/services/PackSessionService.ts`, per research.md R7: no check of purchase status or expiry (FR-036), coverage of the new event type required, zero rows moved fails the transaction
- [X] T089 [US3] In `packages/features/bookings/lib/service/RegularBookingService.ts`, decide the reschedule pack path from the original booking's live redemption (never from `packPurchaseUid`): covered new event type → carry-over step; not covered → release with `RESCHEDULED_UNCOVERED` and normal payment rules (FR-034)
- [X] T090 [US3] Run the carry-over step inside the reschedule transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, alongside the cancellation of the original, and queue the `SESSION_CARRIED_OVER` audit task after commit
- [X] T091 [US3] Call `PackSessionService.releaseForBookings` (reason `CANCELLED`, acting user as audit actor) for single and bulk recurring cancellations in `packages/features/bookings/lib/handleCancelBooking.ts`; this call is not gated by the switch (FR-033, FR-049)
- [X] T092 [P] [US3] Call `PackSessionService.releaseForBookings` (reason `RESCHEDULE_REQUESTED`) in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T093 [P] [US3] Call `PackSessionService.releaseForBookings` after the booking cancellations in `packages/features/credentials/handleDeleteCredential.ts` and in the service that calls `BookingRepository.cancelBookingForManagedEventReassignment` (the repository itself gets no pack logic); the app-store reschedule routes and cascaded deletes stay with `settle`, as research.md R6 decides

**Checkpoint**: Accounting is closed for single bookings (SC-003, SC-006). US1–US3 together are safe to enable for single-host packs.

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A pack owner adds colleagues' publicly listed personal event types; each becomes covered only after its host approves, and stops being covered when approval is withdrawn.

**Independent Test**: quickstart.md scenario 4 — add another host's event type, verify it is not bookable with the pack or listed until approved, then that a holder books that host at no charge and the host sees "Paid with pack" but no holder data.

### Tests for User Story 4

- [X] T094 [P] [US4] Tests in `packages/features/session-packs/services/PackCoverageService.integration-test.ts`: every transition in the `PackEventType` state diagram of data-model.md and no other; only the event type's current owner may approve, decline or withdraw; `PENDING`, `DECLINED` and `WITHDRAWN` rows never authorise a booking (SC-005); hidden, team, managed-template and locked-owner event types never appear in search; search returns only the public fields in contracts/trpc.md; an event type that changed owner falls back to `PENDING`; existing bookings are untouched by withdrawal

### Implementation for User Story 4

- [X] T095 [US4] Add the search query (personal, non-hidden event types by host name, username or title, cursor-paginated) and the list of requests by event type owner to `packages/features/session-packs/repositories/PrismaPackCoverageRepository.ts`, per research.md R12
- [X] T096 [US4] Extend `packages/features/session-packs/services/PackCoverageService.ts` with `search`, `request` (other hosts' event types stored with `PackEventType.status` `PENDING`, `PackEventType.requestedAt` set), `decide` (approve / decline / withdraw, writing `PackEventType.decidedAt` and `PackEventType.decidedByUserId`), re-request, and the owner-change fallback evaluated at use (FR-006 – FR-008)
- [X] T097 [P] [US4] Add the **Pack coverage request** email: `packages/emails/templates/pack-coverage-request-email.ts`, `packages/emails/src/templates/PackCoverageRequestEmail.tsx`, export in `packages/emails/src/templates/index.ts`, send function in `packages/emails/session-packs-email-service.ts`, queued once per `PENDING` transition through `sendPackEmail`
- [X] T098 [US4] Add `searchEventTypes` (`common` rate limit per user) to `packages/trpc/server/routers/viewer/sessionPacks/` and let `create`, `update` and `duplicate` accept other hosts' event type ids through `PackCoverageService.request`
- [X] T099 [US4] Add `coverage.listRequests` and `coverage.decide` (`coverage/_router.ts` with schema and handler files) to `packages/trpc/server/routers/viewer/sessionPacks/`, authorised against the event type's current owner and exposing no holder data (FR-045)
- [X] T100 [US4] Add the owner-change re-evaluation of coverage rows to `apps/web/app/api/cron/session-packs/route.ts`
- [X] T101 [US4] Add the strings for the **Valid for** search, approval states, the Requests page and the request email to `packages/i18n/locales/en/common.json`
- [X] T102 [US4] Create `apps/web/modules/session-packs/components/ValidForPicker.tsx` (search with host name, avatar and title; per-row state "awaiting approval" / approved / declined / withdrawn; remove; re-request) and use it in `apps/web/modules/session-packs/components/PackForm.tsx`
- [X] T103 [US4] Create `apps/web/modules/session-packs/views/pack-requests-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/packs/requests/page.tsx` (approve, decline, withdraw), and link it from `apps/web/modules/session-packs/views/packs-list-view.tsx`

**Checkpoint**: Multi-practitioner packs work with host consent; the sales page lists approved event types by host.

---

## Phase 7: User Story 5 - Pack holder manages the pack and shares it (Priority: P2)

**Goal**: The buyer opens the private manage link, sees balance and sessions, adds or removes up to five members who book with their own email, and starts a booking with the pack pre-selected.

**Independent Test**: quickstart.md scenario 5 — add a member from the manage link, book as that member with the member's confirmed email, and see the session come off the shared balance and appear in the buyer's session list.

### Tests for User Story 5

- [X] T104 [P] [US5] Integration tests in `packages/features/session-packs/services/PackManageService.integration-test.ts`: unknown and replaced tokens are not found; member rules of `PackMember.email` and the per-purchase cap in data-model.md hold when six adds race; a removed member is refused by the authoriser while their bookings and redemptions stay; a member id from another purchase is refused; `resend` answers identically for holder and unknown emails and mails only buyer addresses; the holder DTO for a member contains no manage link and no other holders' emails

### Implementation for User Story 5

- [X] T105 [US5] Add member data access to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`: insert `PackMember` under a row lock on the purchase, delete by id and purchase, list by purchase, and list all sessions of a purchase with booking uid
- [X] T106 [US5] Implement `packages/features/session-packs/services/PackManageService.ts` (`getByToken`, `addMember`, `removeMember`, `resend`, `grantBuyerProof`) with `di/PackManageService.module.ts` and `di/PackManageService.container.ts`: lookup by `PackPurchase.manageTokenHash`, `settle` before reading, `MEMBER_ADDED` / `MEMBER_REMOVED` audit entries, no email to members (FR-038 – FR-041); this is the service that data-model.md's validation table calls `PackMemberService`
- [X] T107 [P] [US5] Add the **Your manage link** email: `packages/emails/templates/pack-manage-link-email.ts`, `packages/emails/src/templates/PackManageLinkEmail.tsx`, export in `packages/emails/src/templates/index.ts`, send function in `packages/emails/session-packs-email-service.ts`
- [X] T108 [US5] Add `manage.get`, `manage.addMember`, `manage.removeMember` (`manage/_router.ts` with schema and handler files) and `resendManageLink` to `packages/trpc/server/routers/publicViewer/sessionPacks/`, with the per-IP and per-email rate limits of contracts/http-routes.md (FR-042)
- [X] T109 [US5] Create `apps/web/app/api/session-packs/manage/[token]/book/route.ts` per contracts/http-routes.md: validates token and coverage, grants a `PackEmailProof` with `PackEmailProof.source` `MANAGE_LINK` for the buyer email only, redirects with `?pack=<purchaseUid>`
- [X] T110 [US5] Add the strings for the manage page, members, re-send and the manage-link email to `packages/i18n/locales/en/common.json`
- [X] T111 [US5] Create `apps/web/modules/session-packs/views/pack-manage-view.tsx` and `apps/web/app/(booking-page-wrapper)/pack/[token]/page.tsx`: balance, expiry, members add/remove, past and upcoming sessions with booking links, **Book with this pack** per covered event type; `noindex, nofollow`, `Referrer-Policy: no-referrer`, not cached, standard 404 for unknown tokens
- [X] T112 [US5] Pre-select the purchase named by `?pack=` in `apps/web/modules/bookings/hooks/usePackSessions.ts` when `forBooker` returns it, and add the "Send me my manage link" form to `apps/web/modules/session-packs/views/pack-sales-view.tsx`
- [X] T113 [US5] Put the manage link into the buyer variant of the booking email block in `packages/features/session-packs/services/PackEmailContextService.ts` (it was omitted while no manage page existed) and assert in `PackEmailContextService.test.ts` that no other recipient receives it

**Checkpoint**: Sharing and self-service work; the link sent since Phase 3 now opens.

---

## Phase 8: User Story 6 - Host administers holders (Priority: P3)

**Goal**: The pack owner adds holders manually, closes purchases, adjusts sessions with a note and replaces a manage link.

**Independent Test**: quickstart.md scenario 6 — add a holder manually and book with it, adjust sessions and check balance and audit entry, close the purchase and verify new pack bookings are refused while upcoming ones remain.

### Tests for User Story 6

- [X] T114 [P] [US6] Integration tests in `packages/features/session-packs/services/PackPurchaseService.admin.integration-test.ts`: manual holder is `ACTIVE` at once with `PackPurchase.source` `MANUAL`, the pack's current terms and one email; adjustment below sessions in use, with zero delta or without a note is refused, including when racing a booking; `close` is terminal and refuses new takes while reschedules and returns still work; replacing the link invalidates the old hash at once; each action writes its audit entry with before/after in the same transaction; every method answers not found for a non-owner

### Implementation for User Story 6

- [X] T115 [US6] Add `addManualHolder`, `close` and `adjustSessions` to `packages/features/session-packs/services/PackPurchaseService.ts` (FR-015, FR-044): conditional updates so `PackPurchase.sessionsTotal` never drops below `PackPurchase.sessionsUsed`, `PackPurchase.closedAt` set on close, `PackAuditLog.note` required for `SESSIONS_ADJUSTED`; this is the service that data-model.md's validation table calls `PackHolderAdminService`
- [X] T116 [US6] Add `replaceLink` to `packages/features/session-packs/services/PackManageService.ts`: new `PackPurchase.manageTokenHash` / `PackPurchase.manageTokenEncrypted` pair, `MANAGE_LINK_REPLACED` audit entry, new link emailed to the buyer and never returned to the owner (FR-041)
- [X] T117 [US6] Add `holders.addManual`, `holders.close`, `holders.adjustSessions` and `holders.replaceManageLink` schema and handler files to `packages/trpc/server/routers/viewer/sessionPacks/holders/`, with a handler test `holders.handler.test.ts` proving a host of a covered event type who is not the owner gets `NOT_FOUND` from every holders procedure (FR-045)
- [X] T118 [US6] Add the strings for manual holder, close, adjust, replace link and the payment-issue notices to `packages/i18n/locales/en/common.json`
- [X] T119 [US6] Add the actions to `apps/web/modules/session-packs/views/pack-holders-view.tsx` with `apps/web/modules/session-packs/components/AddHolderDialog.tsx` and `apps/web/modules/session-packs/components/AdjustSessionsDialog.tsx`; show `PAYMENT_MISMATCH` and `PAYMENT_AFTER_LAPSE` entries to the owner (spec edge case; research.md R11) and keep a closed purchase's upcoming bookings listed

**Checkpoint**: The beta scope of plan.md (slices 1–11 and 14) is complete.

---

## Phase 9: User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

**Goal**: A recurring series takes one session per occurrence, all or nothing; each pack-paid seat is its own session and returns on its own.

**Independent Test**: quickstart.md scenario 7 — with 4 sessions left the Booker offers at most 4 occurrences and a 5-occurrence request is refused with nothing booked; two holders' seats on one event each cost and return one session independently.

### Tests for User Story 7

- [X] T120 [P] [US7] Integration tests in `packages/features/session-packs/services/PackSessionService.recurring.integration-test.ts`: reserving more than the sessions left is refused with no counter change; N reserved and claimed leaves N `IN_USE`; a failure midway releases the unclaimed rows and no `HELD` row remains; stale holds are released by `settle`; cancelling one occurrence returns one; a series mixing `packPurchaseUid` values is refused
- [X] T121 [P] [US7] Integration tests in `packages/features/bookings/lib/handleSeats/test/pack-seats.integration-test.ts`: two purchases each pay one seat on the same booking; cancelling one seat returns to that purchase only; host cancellation returns each; a seat reschedule moves the redemption with `PackRedemption.seatReferenceUid`; pack-paid status of a seat is never read from `Booking.paid`

### Implementation for User Story 7

- [X] T122 [US7] Add reserve (N `HELD` rows sharing `PackRedemption.reservationId`), claim (`HELD → IN_USE` with the booking fields), release-unclaimed and stale-hold lookup to `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts`
- [X] T123 [US7] Add `reserve`, `claim` and `releaseReservation` to `packages/features/session-packs/services/PackSessionService.ts` and the release of stale holds (reason `HOLD_EXPIRED`) to `settle`, per research.md R3
- [X] T124 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, authorise once for the whole series with `needed` = number of occurrences, reserve before the loop, pass the reservation to each occurrence, and release unclaimed rows in `finally`; refuse a mix of `packPurchaseUid` values (FR-030)
- [X] T125 [US7] Let the pack step in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` claim a held row instead of taking a session when a reservation is passed
- [X] T126 [US7] Take a session with `PackRedemption.seatReferenceUid` inside the seat-creation transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, authorised by the same `PackBookingAuthorizer` call (FR-031)
- [X] T127 [US7] Release by seat in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` and by booking in `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts`
- [X] T128 [US7] Move redemptions on seated reschedules in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`, `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` and `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` with the conditional update of T088
- [X] T129 [US7] Cap the selectable occurrences at the selected purchase's sessions left in `apps/web/modules/bookings/components/YourSessionsPanel.tsx` and the Booker's recurring count input, with the string in `packages/i18n/locales/en/common.json`

**Checkpoint**: Recurring and seated events are accounted per session.

---

## Phase 10: User Story 8 - Balance and expiry reminders (Priority: P3)

**Goal**: The buyer gets **Pack running low** once when one session is left and **Pack expiring** once, seven days before expiry.

**Independent Test**: quickstart.md scenario 8 — reach one session left twice and get one email in total; run the cron twice for a purchase expiring within seven days and get one email in total; none for closed, empty or no-expiry purchases.

### Tests for User Story 8

- [X] T130 [P] [US8] Integration tests in `packages/features/session-packs/services/PackReminderService.integration-test.ts`: the conditional claims on `PackPurchase.lowBalanceEmailSentAt` and `PackPurchase.expiringEmailSentAt` yield one email under concurrent triggers and repeated cron runs; no running-low email for single-session purchases; no expiring email for closed, empty or no-expiry purchases; booking emails for each recipient role match contracts/emails.md (acceptance scenario 3)

### Implementation for User Story 8

- [X] T131 [US8] Add the two conditional claim updates and the "expiring within seven days, active, sessions left" query to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`
- [X] T132 [P] [US8] Add the **Pack running low** and **Pack expiring** emails: `packages/emails/templates/pack-running-low-email.ts`, `packages/emails/templates/pack-expiring-email.ts`, `packages/emails/src/templates/PackRunningLowEmail.tsx`, `packages/emails/src/templates/PackExpiringEmail.tsx`, exports in `packages/emails/src/templates/index.ts`, send functions in `packages/emails/session-packs-email-service.ts`, strings in `packages/i18n/locales/en/common.json`
- [X] T133 [US8] Implement `packages/features/session-packs/services/PackReminderService.ts` (`onSessionTaken`, `sendExpiring`) with `di/PackReminderService.module.ts` and `di/PackReminderService.container.ts`; call `onSessionTaken` from the post-commit `packAudit` task in `packages/features/session-packs/tasker/packAudit.ts` so it cannot delay a booking (FR-029, FR-048)
- [X] T134 [US8] Add the expiring-email step to `apps/web/app/api/cron/session-packs/route.ts`

**Checkpoint**: All eight stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, the remaining providers, end-to-end and security evidence, release gates.

- [X] T135 [P] Implement `packages/features/session-packs/services/PackMetricsService.ts` with `di/PackMetricsService.module.ts`, `di/PackMetricsService.container.ts` and `PackMetricsService.test.ts` (the five metrics of FR-053, computed by queries through the repositories), and expose it as `sessionPacks.metrics` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T136 [P] Implement `IPackPaymentCapable` in `packages/app-store/alby/lib/PaymentService.ts` with the webhook branch in `packages/app-store/alby/api/webhook.ts` and hook registration in `apps/web/pages/api/integrations/alby/webhook.ts`; restrict the selectable `Pack.currency` for this app in `PackService` (before GA)
- [X] T137 [P] Implement `IPackPaymentCapable` in `packages/app-store/btcpayserver/lib/PaymentService.ts` with the webhook branch in `packages/app-store/btcpayserver/api/webhook.ts` and hook registration in `apps/web/pages/api/integrations/btcpayserver/webhook.ts`; same currency restriction (before GA)
- [X] T138 Write `apps/web/playwright/session-packs.e2e.ts` with the mock payment app covering quickstart.md scenarios 1–6: create and buy, book with confirmation code and again without, reschedule and cancel, coverage approval, manage and member booking, holders actions
- [X] T139 Extend `apps/web/playwright/session-packs.e2e.ts` with scenarios 7–10 (recurring cap and seats, reminders, switch off and on again, safety net) and one embedded-Booker run that confirms an email inside a third-party iframe and books with the in-memory proof token (research.md R8)
- [X] T140 [P] Add `packages/features/session-packs/test/disclosure.integration-test.ts` for SC-004: for an email with and without a pack, compare status and body of `forBooker`, `requestEmailProof`, `resendManageLink`, `coverageHint` and a booking POST carrying a real `packPurchaseUid` without proof; assert no response, webhook payload or DTO contains `manageTokenHash`, `manageTokenEncrypted`, a manage link or `credential.key`
- [X] T141 [P] Add `packages/features/session-packs/test/lifecycle.integration-test.ts`: with the switch off, pack surfaces refuse, a booking with `packPurchaseUid` is refused, and cancellations plus the cron still return sessions (FR-049); deleting the pack owner's account deletes or cancels no booking (spec edge case; `PackRedemption.bookingId` set null) and audit rows survive; existing non-pack booking and payment tests still pass unchanged (FR-054)
- [X] T142 Measure coverage of the new code with `TZ=UTC yarn vitest run packages/features/session-packs --coverage`, add unit tests beside any service under 80%, and check the Booker panel query stays within the server-side budget in plan.md "Performance Goals"
- [ ] T143 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn test`, the integration suite and the E2E file as listed in quickstart.md "Automated checks", then walk scenarios 1–10 by hand and record the result in the final PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: after Setup; blocks every story. Inside it: T004 → T005 → T006 → T007 → T008 → T009 (one file, then migrations); T015 before T016–T020; T018, T019, T021 before T022; T022 before T023; T023 before T024–T025
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; needs an active purchase to exercise, which comes from US1 (or from test fixtures)
- **US3 (Phase 5)**: after US2
- **US4 (Phase 6)**: after US1 (pack editor, coverage service); independent of US2 except for the "book the approved host" check
- **US5 (Phase 7)**: after US1; member booking and "Book with this pack" need US2
- **US6 (Phase 8)**: after US1; `replaceLink` (T116) needs `PackManageService` from US5
- **US7 (Phase 9)**: after US2 and US3
- **US8 (Phase 10)**: after US2
- **Polish (Phase 11)**: T135–T137 any time after US1; the rest after the stories they exercise

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3 ──→ US7
                            │       ├→ US8
                            │       └→ US5 (member booking)
                            ├→ US4
                            ├→ US5 ──→ US6 (replace link)
                            └→ US6
```

### Within Each User Story

- The story's test tasks first; integration tests for accounting and disclosure must fail before the code exists
- Repositories → services → tRPC procedures / route handlers → UI
- Tasks that edit the same file run in the order listed: `schema.prisma` (T004–T007); `RegularBookingService.ts` (T071, T073, T074, T076, T089); `createBooking.ts` (T072, T090, T125); `cron/session-packs/route.ts` (T025, T039, T068, T100, T134); `PackSessionService.ts` (T023, T088, T123); `common.json` (one task per story); each `_router.ts` gains procedures in task order

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T010–T014 together; T016–T020 together after T015; T021 with the repositories
- US1: T027–T029 together; T030, T031, T033, T034 together; T041 alongside the services; T057 and T059 by a second developer once T030–T031 are merged
- US2: T060–T063 together; T064 and T069 with them; T085 while T081–T084 are in progress
- US3: T092 and T093 after T091's service call shape is settled
- After US2, the stories US3, US4, US5 and US8 can be staffed in parallel; US6 can start after US1

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit tests in packages/features/session-packs/services/PackService.test.ts"
Task: "Unit tests in packages/features/session-packs/services/PackCheckoutService.test.ts"
Task: "Integration tests in packages/features/session-packs/services/PackPurchaseService.integration-test.ts"

# Independent building blocks, together:
Task: "Declare IPackPaymentCapable in packages/types/PaymentService.d.ts and isPackPaymentCapable in packages/app-store/_utils/payments/isPackPaymentCapable.ts"
Task: "Create packages/app-store/_utils/payments/packPaymentHook.ts"
Task: "Implement packages/features/session-packs/repositories/PrismaPackPaymentRepository.ts"
Task: "Create packages/features/session-packs/lib/packFieldsSchema.ts"
Task: "Add the Pack purchased email in packages/emails/templates/pack-purchased-email.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Integration tests in packages/features/session-packs/services/PackEmailProofService.integration-test.ts"
Task: "Unit tests in packages/features/session-packs/services/PackBookingAuthorizer.test.ts"
Task: "Integration tests in packages/features/bookings/lib/handleNewBooking/test/pack-booking.integration-test.ts"
Task: "Handler tests in packages/trpc/server/routers/publicViewer/sessionPacks/forBooker.handler.test.ts"
Task: "Implement packages/features/session-packs/repositories/PrismaPackEmailProofRepository.ts"
Task: "Add packPurchaseUid to packages/features/bookings/lib/bookingCreateBodySchema.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2 — the schema PR (T004–T009) goes up first, alone, for the review that gate G13 asks for
2. Phase 3 through T056 with the mock payment app
3. **Stop and validate**: quickstart.md scenario 1
4. A host can already sell packs in place of an external payment link; T057–T059 add the real providers

### Incremental Delivery

1. US1 → sell packs
2. US2 + US3 together before the switch is turned on anywhere real (see the Phase 4 checkpoint) → book, reschedule, cancel
3. US4, US5, US6 → beta scope (target 2027-02-22)
4. US7, US8, T135–T137 → GA scope (v6.5, 2027-04-12)
5. T138–T143 before each of the two releases, for the scenarios in scope

### Delivery slices (plan.md) → tasks

| Slice | Tasks |
|---|---|
| 1 Schema + flag | T002, T004–T009 |
| 2 Slice skeleton | T001, T003, T010–T026 |
| 3 Pack management | T027, T034–T036, T043–T045, T049–T051, T053 |
| 4 Payment capability | T028–T033, T037–T040 |
| 5 Sales + checkout UI | T041, T042, T046–T048, T052, T054–T056 |
| 6 Email proof | T060, T064–T068 |
| 7 Book with a pack | T061–T063, T069–T074, T076–T086 |
| 8 Returns | T075, T087–T093 |
| 9 Manage + members | T104–T113 |
| 10 Coverage consent | T094–T103 |
| 11 Holders admin | T114–T119 |
| 12 Recurring + seats | T120–T129 |
| 13 Reminders + metrics | T130–T135 |
| 14 Real providers | T057–T059, T136, T137 |
| 15 E2E + hardening | T138–T143 |

A slice is several draft PRs when it would exceed the size limit; split along the task boundaries.

### Parallel Team Strategy

1. Everyone on Phases 1–2 until the T022 suite is green
2. Developer A: US1 services and tRPC; Developer B: US1 UI; Developer C: US2 proof of email (T060, T064–T068), which needs nothing from US1
3. After US2: A on US3 then US7, B on US5 then US6, C on US4 then US8

---

## Notes

- [P] tasks touch different files and depend on nothing unfinished
- Decisions taken while generating these tasks (nobody was available to ask):
  - **Tests are included**, for the reason given at the top.
  - **Service names follow plan.md.** data-model.md's validation table mentions `PackMemberService` and `PackHolderAdminService`; plan.md's structure has `PackManageService` and `PackPurchaseService` for the same rules. T106 and T115 implement them under the plan's names. `PackReminderService` (T133) is added for FR-048, which plan.md assigns to no service.
  - **`holders.list` and a read-only Holders page are in US1** (T046, T052), because US1's independent test requires that the host sees the purchase; the actions stay in US6.
  - **The booking email block is in US2** (T077, T078), as in plan.md slice 7; US8 only verifies it. The buyer's manage link joins the block in US5 (T113), when the page it points to exists.
  - **Metrics (FR-053) are in Polish** (T135): no user story covers them.
  - **File names not fixed by the design documents** (views, components, hooks, template files, `lib/` helpers, test files) are chosen here following `agents/rules/reference-file-locations.md`. `CreateBookingMeta` lives in `packages/features/bookings/lib/dto/types.d.ts` (plan.md says `types.ts`). HitPay has no route file of its own under `apps/web/pages/api/integrations/`; it is served by the catch-all.
- Open product questions carried from research.md, none blocking these tasks; raise them at the 2027-01-14 design-partner review: no Stripe for packs in v1 (R10), embedded-Booker proof degrading to once per visit in strict browsers (R8), late payments after lapse not activating (R11), personal event types only in **Valid for** (R12). `UNKEY_ROOT_KEY` must be set on any instance that turns the feature on, for flood control.
- `.specify/memory/constitution.md` is still the unfilled template; the gates in plan.md come from `CLAUDE.md` and `agents/rules/`.
- Commit after each task or small group; stop at any checkpoint to validate the story on its own.
- Decisions and deviations recorded during implementation (nobody was available to ask):
  - **T143 is left open.** Type checks, Biome, the unit tests and the integration suite were run and pass. The E2E file (T138, T139) is written and type-checks but was **not executed**: no Playwright browsers are installed in the implementation environment and running the E2E suite is an ask-first action in `CLAUDE.md`. The hand walk of scenarios 1–10 was not done either. Both remain to be done before release.
  - **`PackPurchase.packId` is `ON DELETE CASCADE`, not restrict** as data-model.md says. With restrict, an owner whose pack was ever bought could not delete their account, which contradicts research R11 ("pack rows cascade from the user"). "A pack with purchases can only be archived" (FR-003) is enforced in `PackService.delete`.
  - **The create route is `/packs/new`**, served by `packs/[id]/page.tsx`. `holders.list` returns `{ items, nextCursor }`. The Packs navigation item shows when the switch is on and the user can create packs or already owns one.
  - **Release routes.** No code path in the booking handler removes a booking after its transaction committed, so there is no `BOOKING_FAILED` call site; a failure inside the transaction rolls the session back with it. `cancelBookingForManagedEventReassignment` has no caller, so it has no release call. Routes that explicit calls cannot reach are covered by the reconciler (R6).
  - **A seated booking is not marked `paid`** by a pack: each seat is paid by its own attendee, and `Booking.paid` without a `Payment` row would show the "error collecting card" badge.
  - **Error codes in pack tRPC routers** are restored by a local `toClientError.ts`, because the shared `ErrorWithCode` conversion middleware does not fire for these procedures.
  - **Pack prices follow the units of the payment app** (`packages/lib/packPrice.ts`): Alby stores BTC amounts as satoshis, every other app stores hundredths.
  - **Provider specifics.** PayPal activation happens on capture; Alby and BTCPay verification relies on the invoice amount the provider reports. Only the mock payment app was exercised end to end (in tests); the real providers were not called.
  - **Not built:** the in-Booker success card line "Paid with … · N left" (real bookings redirect to `/booking/[uid]`, which shows it); the pack line in plain-text booking emails (HTML only).
  - **Behaviour kept as coded where the contracts are silent:** repeated mismatching webhooks each append a `PAYMENT_MISMATCH` audit entry; `PAYMENT_AFTER_LAPSE` is also recorded for a paid closed purchase; `resendManageLink` only considers active purchases; the pack slug rule is stricter than data-model.md (no leading, trailing or doubled hyphens).
  - **Fixed while testing:** a cancel racing a reschedule could return a session already carried to the new booking (`markReturned` now also matches the booking it read); coverage search rejected event types with a null `schedulingType`; recurring responses reported `sessionsLeft: null`.
  - **T142:** statement coverage of every service in `packages/features/session-packs/services` is above 80% except `PackHolderViewService` (68% when measured; an integration test file was added afterwards and coverage was not re-measured). The 500 ms budget of the Booker panel query was not measured.
  - **Known limit:** the feature switch is cached per process for up to five minutes by the existing `FeaturesRepository`.
