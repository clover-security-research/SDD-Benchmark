---

description: "Task list for Session Packs — sell sessions in bundles"
---

# Tasks: Session Packs — sell sessions in bundles

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names unit, integration and E2E layers (plan.md "Testing", delivery slice 17), the spec's success criteria SC-003 to SC-007 are verified by tests, and the repository requires coverage for new code (`agents/rules/testing-coverage-requirements.md`). Unit tests are `*.test.ts`, database tests are `*.integration-test.ts`; run everything with `TZ=UTC`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Monorepo layout from plan.md "Project Structure"; all paths are relative to the repository root.

- Domain slice: `packages/features/session-packs/` (`repositories/`, `services/`, `lib/`, `di/`)
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/`, `packages/trpc/server/routers/publicViewer/sessionPacks/`
- Web: `apps/web/app/` (pages, route handlers), `apps/web/modules/session-packs/` (views, components, booker, hooks)
- Payment providers: `packages/app-store/<app>/lib/SessionPackCheckout.ts`
- Emails: `packages/emails/`; strings: `packages/i18n/locales/en/common.json`

## Rules that apply to every task

- Entity fields, limits, enum values and state transitions come from [data-model.md](./data-model.md); tasks cite the field (`Entity.field`) instead of repeating the rule. Interfaces come from [contracts/](./contracts/); design decisions from [research.md](./research.md) (R1–R12, F1–F15).
- Repository conventions are binding (`CLAUDE.md`, `agents/rules/`): Prisma only in repositories and with `select`; services receive repositories through DI modules and containers in `packages/features/session-packs/di/`; `ErrorWithCode` outside tRPC routers; no `@calcom/trpc` import in `packages/features`, no `@calcom/features` import in `packages/app-store`; direct imports, no barrels; no `as any`; every UI string through `t()` with a key in `common.json`; never select `credential.key` into a response.
- Every new router procedure, page, route handler and the redemption service calls the flag guard from T010 (FR-049).
- Every state change on a purchase, use, member or coverage row writes its `SessionPackAudit` row in the same transaction (FR-050, research R9).
- Email addresses pass through `normalizeEmail` (T009) on write and before any comparison (FR-052).
- Each delivery slice in plan.md is one draft pull request under 500 changed lines and 10 code files; split a task's work over two pull requests rather than exceed that.

## Decisions taken while generating tasks

Nobody was available to ask; these were decided from the design documents.

- **Tests are included** (see "Tests" above), written before the implementation they cover within each story.
- **"Ask first" gate stays open.** plan.md records that the schema change and the multi-package change need explicit approval before the first pull request merges. T001 carries that gate; nothing in this list grants the approval.
- **Maintenance cron starts in US1.** Abandoned-checkout cleanup (FR-016) belongs to selling, so the cron route and `SessionPackMaintenanceService` are created in US1 and extended in US3 (lapsed, orphaned, drift) and US8 (Pack expiring), instead of arriving whole in plan.md slice 16.
- **Booking email block and webhook field are in US2** (FR-047, FR-051), because US2's story text promises the pack line in the confirmation email. plan.md groups them in slice 16; the pull-request split is unchanged, only the order.
- **Seat-level call sites of research R2 are in US7**, with the rest of seated-event support; the non-seated ones are in US3.
- **US2 must not be switched on without US3.** Until T079–T080 land, a reschedule of a pack booking would inherit `paid` with no session (research F4), and the second half of US2 acceptance scenario 7 (decline returns the session) is delivered by T081. Everything merges behind the disabled `session-packs` flag, so this constrains enabling the flag, not merging.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, flag key, error code and DI tokens that everything else names

- [ ] T001 Open the first pull request as a draft and request the "Ask first" approval for the schema change and the multi-package change, quoting the rows in `specs/001-session-packs/plan.md` "Complexity Tracking" and research.md "Open points for review"; do not merge any slice until it is given — **Not done (implement run):** this run may not commit, push or open pull requests and nobody was available to approve; the "Ask first" approval for the schema and multi-package change is still owed before any slice merges. The change set is also far above the 500-line / 10-file PR limit and must be split along the slices in "Dependencies" before review.
- [X] T002 [P] Add `"session-packs": boolean` to `AppFlags` (and any default/initial flag map in the same file) in `packages/features/flags/config.ts`
- [X] T003 [P] Add `SessionPackNotUsable` to `ErrorCode` in `packages/lib/errorCodes.ts`, mapped to HTTP 400 wherever that file's neighbours map codes to statuses
- [X] T004 [P] Create `packages/features/session-packs/di/tokens.ts` (`SESSION_PACKS_DI_TOKENS`, one token and one module token per repository and service listed in plan.md) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, flag, shared helpers, DTOs and router shells that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add models `SessionPack` and `SessionPackEventType` and enum `SessionPackCoverageStatus` to `packages/prisma/schema.prisma` exactly as data-model.md defines `SessionPack.ownerId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.credentialId`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.archivedAt`, `SessionPackEventType.packId`, `SessionPackEventType.eventTypeId`, `SessionPackEventType.status`, `SessionPackEventType.decidedById`, `SessionPackEventType.decidedAt`, with the unique constraints, indexes and referential actions listed under each entity
- [X] T006 Add models `SessionPackPurchase`, `SessionPackPayment`, `SessionPackMember` and enums `SessionPackPurchaseStatus`, `SessionPackPurchaseSource` to `packages/prisma/schema.prisma` as data-model.md defines `SessionPackPurchase.uid`, `SessionPackPurchase.packId`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.status`, `SessionPackPurchase.source`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.pricePaid`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.closedAt`, `SessionPackPurchase.manageTokenHash`, `SessionPackPurchase.manageTokenEncrypted`, `SessionPackPurchase.lowBalanceEmailSentAt`, `SessionPackPurchase.expiringEmailSentAt`, `SessionPackPayment.purchaseId`, `SessionPackPayment.appSlug`, `SessionPackPayment.externalId`, `SessionPackPayment.amount`, `SessionPackPayment.currency`, `SessionPackPayment.receivingAccount`, `SessionPackPayment.success`, `SessionPackPayment.data`, `SessionPackMember.purchaseId`, `SessionPackMember.name`, `SessionPackMember.email`, with their constraints and indexes (depends on T005, same file)
- [X] T007 Add models `SessionPackUse`, `SessionPackEmailConfirmation`, `SessionPackEmailCodeAttempt`, `SessionPackAudit` and enums `SessionPackUseStatus`, `SessionPackReturnReason`, `SessionPackEmailConfirmationMethod`, `SessionPackAuditAction`, `SessionPackAuditActorType` to `packages/prisma/schema.prisma` as data-model.md defines `SessionPackUse.purchaseId`, `SessionPackUse.bookingId`, `SessionPackUse.bookingUid`, `SessionPackUse.seatReferenceUid`, `SessionPackUse.bookerEmail`, `SessionPackUse.status`, `SessionPackUse.movedFromUseId`, `SessionPackUse.returnReason`, `SessionPackUse.endedAt`, `SessionPackEmailConfirmation.browserTokenHash`, `SessionPackEmailConfirmation.email`, `SessionPackEmailConfirmation.method`, `SessionPackEmailConfirmation.purchaseId`, `SessionPackEmailConfirmation.expiresAt`, `SessionPackEmailCodeAttempt.emailHash`, `SessionPackEmailCodeAttempt.failures`, `SessionPackEmailCodeAttempt.windowStartedAt`, `SessionPackAudit.id`, `SessionPackAudit.packId`, `SessionPackAudit.purchaseUid`, `SessionPackAudit.bookingUid`, `SessionPackAudit.action`, `SessionPackAudit.actorType`, `SessionPackAudit.actorUserId`, `SessionPackAudit.actorEmail`, `SessionPackAudit.usedBefore`, `SessionPackAudit.usedAfter`, `SessionPackAudit.note`, `SessionPackAudit.data`, with their constraints and indexes (depends on T006, same file)
- [X] T008 Create the tables migration with `yarn prisma migrate dev --create-only --name add_session_packs` in `packages/prisma/migrations/<ts>_add_session_packs/migration.sql`, then add by hand the `CHECK` on data-model.md `SessionPackPurchase.sessionsUsed` / `SessionPackPurchase.sessionsTotal` and the two partial unique indexes described under data-model.md `SessionPackUse` constraints (one `IN_USE` row per `SessionPackUse.bookingId` where `SessionPackUse.seatReferenceUid` is null; one `IN_USE` row per `SessionPackUse.seatReferenceUid`); run `yarn prisma generate`
- [X] T009 [P] Create `normalizeEmail` (trim, lower-case, plus-addressing kept; research R12) in `packages/features/session-packs/lib/normalizeEmail.ts` with `packages/features/session-packs/lib/normalizeEmail.test.ts`
- [X] T010 [P] Create `assertSessionPacksEnabled` (reads the `session-packs` flag globally as in research F10; throws `ErrorWithCode.Factory.NotFound`) in `packages/features/session-packs/lib/assertSessionPacksEnabled.ts` with `packages/features/session-packs/lib/assertSessionPacksEnabled.test.ts` (depends on T002)
- [X] T011 [P] Create the flag seed migration `packages/prisma/migrations/<ts>_seed_session_packs_feature/migration.sql` following data-model.md "Feature flag" and `agents/rules/data-prisma-feature-flags.md` (slug `session-packs`, disabled)
- [X] T012 [P] Extract the "can manage this event type" rule from `eventOwnerProcedure` into `packages/features/eventtypes/lib/canManageEventType.ts` (research R6, F13), make `packages/trpc/server/routers/viewer/eventTypes/util.ts` call it with unchanged behaviour, and cover owner, assigned user, team admin/owner and stranger in `packages/features/eventtypes/lib/canManageEventType.test.ts`
- [X] T013 [P] Create DTOs with string-literal unions for every enum in `packages/lib/dto/SessionPackDto.ts` (`SessionPackDto`, `SessionPackWithEventTypesDto`, `SessionPackSalesPageDto`) and `packages/lib/dto/SessionPackPurchaseDto.ts` (`SessionPackPurchaseDto`, `SessionPackPurchaseWithMembersAndUsesDto`, `SessionPackForBookerDto`), shaped by contracts/trpc-api.md and excluding everything data-model.md "DTOs" forbids
- [X] T014 Create `PrismaSessionPackAuditRepository` (append-only `create` taking an optional transaction client; no update or delete method) in `packages/features/session-packs/repositories/PrismaSessionPackAuditRepository.ts` with `packages/features/session-packs/di/SessionPackAuditRepository.module.ts`, writing data-model.md `SessionPackAudit.action`, `SessionPackAudit.actorType`, `SessionPackAudit.usedBefore`, `SessionPackAudit.usedAfter` (depends on T004, T008)
- [X] T015 Create empty routers `packages/trpc/server/routers/viewer/sessionPacks/_router.ts` and `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts`, each behind a middleware that calls the T010 guard and answers `NOT_FOUND` when the flag is off, and mount them as `sessionPacks` in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/server/routers/publicViewer/_router.tsx` (depends on T010)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host with a payment app creates a pack covering their own event types, gets a sales page and a Packs tab, and a client buys the pack; the purchase activates only on a matching provider-confirmed payment and the buyer gets the Pack purchased email.

**Independent Test**: quickstart.md scenario 1: create a pack as `pro`, buy it on `/payment/packs/pro/<slug>` with Mock Payment App, see it `ACTIVE` with an expiry and the email; an unpaid checkout stays unpaid; delete is refused once a purchase exists.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T016 [P] [US1] Unit tests for pack definitions in `packages/features/session-packs/services/SessionPackService.test.ts`: every refusal in US1 acceptance scenario 5 names its field; slug unique per owner; credential must be the caller's payment app with a pack provider and the currency; delete refused with any purchase row; archive takes the pack off sale; duplicate gets a free slug
- [X] T017 [P] [US1] Unit tests for checkout and activation in `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`: snapshots taken at checkout (FR-014); per-email limit counts only ever-activated purchases (FR-015); `activateIfPaid` activates only when provider state is paid and amount, currency and receiving account all match; unpaid, mismatch and already-active change nothing and send no email
- [X] T018 [P] [US1] Database test in `packages/features/session-packs/services/SessionPackPurchaseService.integration-test.ts`: ten concurrent `activateIfPaid` calls for one purchase produce one activation, one `PURCHASE_ACTIVATED` audit row and one email (FR-013); stale `AWAITING_PAYMENT` purchases are removed after 24 h and never counted towards the limit
- [X] T019 [P] [US1] Handler tests in `packages/trpc/server/routers/viewer/sessionPacks/sessionPacks.handler.test.ts`: every owner procedure answers `NOT_FOUND` for a pack owned by someone else and when the flag is off (FR-045, FR-049)
- [X] T020 [P] [US1] Route test in `apps/web/pages/api/session-packs/payment/[app]/webhook.test.ts`: unverifiable request → 400 and no change; unknown `externalId` → 200 no effect; repeat → 200 no second email; mismatch → 200 and purchase still unpaid (contracts/http-endpoints.md "Payment notifications")

### Implementation for User Story 1

**Pack definitions (plan.md slices 2–4)**

- [X] T021 [P] [US1] Create Zod schemas for pack input in `packages/features/session-packs/lib/schemas.ts`, enforcing the limits of data-model.md `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, and requiring at least one event type id (FR-002)
- [X] T022 [P] [US1] Create `PrismaSessionPackRepository` (create, update, findById, findByOwnerIdAndSlug, findManyByOwnerId with active-purchase counts, setArchivedAt, delete, countPurchases; optional transaction client) in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` with `packages/features/session-packs/di/SessionPackRepository.module.ts`
- [X] T023 [P] [US1] Create `PrismaSessionPackCoverageRepository` (add, remove, findByPackId with event type title/slug and host name/username/avatar, findByPackIdAndEventTypeId, existsForEventTypeId) in `packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts` with `packages/features/session-packs/di/SessionPackCoverageRepository.module.ts`
- [X] T024 [US1] Create `SessionPackCoverageService` with `addEventType`/`removeEventType` for event types the owner can manage (saved with data-model.md `SessionPackEventType.status` `OWNER_MANAGED`, using `canManageEventType` from T012), `isCovered(packId, eventTypeId)` and `listCovered(packId)` implementing data-model.md "Covered" including the live check, in `packages/features/session-packs/services/SessionPackCoverageService.ts` with `packages/features/session-packs/di/SessionPackCoverageService.module.ts`; event types the owner cannot manage are refused until T089
- [X] T025 [US1] Create `SessionPackService` (create, update, duplicate, archive, unarchive, delete, list, get, `listPaymentApps`, `isOnSale` per data-model.md "On sale") in `packages/features/session-packs/services/SessionPackService.ts` with `di/SessionPackService.module.ts` and `di/SessionPackService.container.ts`; it validates data-model.md `SessionPack.credentialId` against the caller's installed payment apps that have a provider (T030) and support the currency (FR-003), slugifies and checks `SessionPack.slug`, and applies data-model.md "Delete" (depends on T021–T024)
- [X] T026 [US1] Add owner procedures `list`, `get`, `paymentApps`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `addEventType`, `removeEventType` as `*.handler.ts` / `*.schema.ts` under `packages/trpc/server/routers/viewer/sessionPacks/` and register them in `packages/trpc/server/routers/viewer/sessionPacks/_router.ts`, following contracts/trpc-api.md "Owner: packs" and "Owner: Valid for" including the owner-only rule and error codes (depends on T015, T025)
- [X] T027 [P] [US1] Create tRPC hooks for the owner procedures in `apps/web/modules/session-packs/hooks/useSessionPacks.ts`
- [X] T028 [US1] Create the Packs list view (create, edit, duplicate, archive, delete with the "archive instead" offer) in `apps/web/modules/session-packs/views/session-packs-listing-view.tsx` and its page with the flag and session checks in `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/packs/page.tsx` (contracts/pages-emails-webhooks.md "Pages")
- [X] T029 [US1] Create the pack form view (Details and **Valid for** limited to own event types; payment-app selector from `paymentApps`; field-level errors) in `apps/web/modules/session-packs/views/session-pack-form-view.tsx` with `apps/web/modules/session-packs/components/ValidForPicker.tsx`, and pages `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/packs/new/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/packs/[packId]/page.tsx` (404 for anyone but the owner, checked in `page.tsx`)

**Checkout and activation (plan.md slices 5–6)**

- [X] T030 [P] [US1] Declare `SessionPackCheckoutProvider` (`createCheckout`, `fetchPaymentState`, `parseNotification`; research R3) in `packages/types/SessionPackCheckout.d.ts` and create the app-slug → provider map in `packages/app-store/_utils/payments/sessionPackCheckoutProviders.ts`, with `mock-payment-app` excluded in production
- [X] T031 [P] [US1] Implement the Stripe provider (signature check with `STRIPE_WEBHOOK_SECRET_APPS`, state read from the Stripe API, receiving account from the owner's credential) in `packages/app-store/stripepayment/lib/SessionPackCheckout.ts` with `packages/app-store/stripepayment/lib/SessionPackCheckout.test.ts`
- [X] T032 [P] [US1] Implement the mock provider for local and automated runs in `packages/app-store/mock-payment-app/lib/SessionPackCheckout.ts`
- [X] T033 [P] [US1] Implement the PayPal provider (verify-webhook call as in `packages/app-store/paypal/api/webhook.ts`) in `packages/app-store/paypal/lib/SessionPackCheckout.ts` with `packages/app-store/paypal/lib/SessionPackCheckout.test.ts`
- [X] T034 [P] [US1] Create Manage-token helpers (generate, SHA-256 hash, `symmetricEncrypt`/decrypt from `packages/lib/crypto.ts`) in `packages/features/session-packs/lib/manageToken.ts` with `packages/features/session-packs/lib/manageToken.test.ts`, producing data-model.md `SessionPackPurchase.manageTokenHash` and `SessionPackPurchase.manageTokenEncrypted`
- [X] T035 [US1] Create `PrismaSessionPackPurchaseRepository` in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `di/SessionPackPurchaseRepository.module.ts`: `createWithPayment` (writes the snapshots data-model.md `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.pricePaid`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays` and the expected `SessionPackPayment.amount`, `SessionPackPayment.currency`, `SessionPackPayment.receivingAccount`, `SessionPackPayment.externalId`), `findByUid`, `findByPaymentExternalId`, `activate` as the guarded update described under data-model.md `SessionPackPurchase` "State transitions" (sets `SessionPackPurchase.activatedAt`, `SessionPackPurchase.expiresAt`, `SessionPackPayment.success`; returns whether a row changed), `countActivatedByPackIdAndEmail`, `deleteAwaitingPaymentOlderThan`
- [X] T036 [P] [US1] Create the Pack purchased email (pack title, host, sessions, expiry, Manage pack link; buyer only) in `packages/emails/templates/session-pack-purchased-email.ts` and `packages/emails/src/templates/SessionPackPurchasedEmail.tsx`, exported the way `packages/emails/src/templates` exposes its other templates
- [X] T037 [US1] Create `SessionPackNotificationService.sendPurchased` (decrypts the token only to build the buyer's email; called after commit, a failed send never undoes the change; research R10) in `packages/features/session-packs/services/SessionPackNotificationService.ts` with `di/SessionPackNotificationService.module.ts` (depends on T034, T036)
- [X] T038 [US1] Create `SessionPackPurchaseService` with `startCheckout` (on-sale check, per-email limit, snapshots, provider `createCheckout`, schedule T039, audit `PURCHASE_STARTED`, `core` rate limits per research R8) and `activateIfPaid` (research R4: always `fetchPaymentState`, compare, guarded activate, audit `PURCHASE_ACTIVATED`, email only from the call that changed the row) in `packages/features/session-packs/services/SessionPackPurchaseService.ts` with `di/SessionPackPurchaseService.module.ts` and `di/SessionPackPurchaseService.container.ts` (depends on T030, T035, T037)
- [X] T039 [US1] Add tasker task `sessionPackReconcilePayment` (payload `{ purchaseId }`, a few attempts over the first hour, calls `activateIfPaid`) in `packages/features/tasker/tasks/sessionPackReconcilePayment.ts`, registered in `packages/features/tasker/tasks/index.ts` and typed in `packages/features/tasker/tasker.ts`
- [X] T040 [US1] Create the raw-body notification route `apps/web/pages/api/session-packs/payment/[app]/webhook.ts` per contracts/http-endpoints.md "Payment notifications": verify with the provider's `parseNotification`, look up by data-model.md `SessionPackPayment.externalId`, call `activateIfPaid`; 404 when the flag is off

**Selling (plan.md slice 7)**

- [X] T041 [US1] Add public procedures `salesPage`, `listForProfile`, `startCheckout`, `purchaseStatus` under `packages/trpc/server/routers/publicViewer/sessionPacks/` and register them in its `_router.ts`, per contracts/trpc-api.md "Public" (covered event types only, grouped by host; `purchaseStatus` reads only and returns nothing but the status)
- [X] T042 [P] [US1] Create the sales page (title and description rendered as text, sessions, price, validity, covered event types grouped by host with name and avatar, name and email form, checkout) in `apps/web/modules/session-packs/views/session-pack-sales-view.tsx` and `apps/web/app/(use-page-wrapper)/payment/packs/[user]/[pack]/page.tsx`; 404 when archived, off sale, unknown or flag off
- [X] T043 [P] [US1] Create the Pack purchased page ("Payment received" / "Waiting for payment", no pack, buyer or balance details, triggers nothing) in `apps/web/modules/session-packs/views/session-pack-purchased-view.tsx` and `apps/web/app/(use-page-wrapper)/payment/pack-purchased/[purchaseUid]/page.tsx`
- [X] T044 [P] [US1] Add the **Packs** tab (`?tab=packs`, absent when the user has no on-sale pack or the flag is off) to `apps/web/modules/users/views/users-public-view.tsx`
- [X] T045 [P] [US1] Add the **Packs** navigation item (flag on and the user has an installed payment app; research R12) to `apps/web/modules/shell/navigation/Navigation.tsx`
- [X] T046 [US1] Create `SessionPackMaintenanceService.run` with the abandoned-checkout cleanup (FR-016) in `packages/features/session-packs/services/SessionPackMaintenanceService.ts` with `di/SessionPackMaintenanceService.module.ts` and `.container.ts`, the cron route `apps/web/app/api/cron/session-packs/route.ts` authorised with `CRON_API_KEY` like the existing cron routes and answering the shape in contracts/http-endpoints.md "Maintenance", and the hourly entry in `apps/web/vercel.json`
- [X] T047 [US1] Add every string used by T028, T029, T036, T042–T045 to `packages/i18n/locales/en/common.json`

**Checkpoint**: A pack can be defined, sold and paid for; purchases activate exactly once

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A client who has shown the email is theirs sees **Your sessions** in the Booker and books a covered event type as paid, with exactly one session taken in the same transaction as the booking; nobody else learns anything about the pack or can spend it.

**Independent Test**: quickstart.md scenario 2: confirm the buyer's email by code, book with the pack (no payment step, balance −1, "Paid with … · n left"), then replay the request from another browser without the cookie and get HTTP 400 "This pack can't be used for this booking." with no booking.

### Tests for User Story 2 ⚠️

- [X] T048 [P] [US2] Unit tests in `packages/features/session-packs/services/SessionPackRedemptionService.test.ts`: each cause in contracts/http-endpoints.md "Refusal" (flag off, unknown uid, unpaid, closed, expired, empty, not covered, email not buyer or member, email not confirmed, proof scoped to another purchase) throws the same `ErrorCode.SessionPackNotUsable`; guest emails never make a booking eligible
- [X] T049 [P] [US2] Unit tests in `packages/features/session-packs/services/SessionPackEmailProofService.test.ts`: signed-in verified primary and secondary emails count; code confirmation lasts per data-model.md `SessionPackEmailConfirmation.expiresAt`; five failed codes in 15 minutes lock the address without Unkey; expired or foreign-browser confirmations are not honoured
- [X] T050 [P] [US2] Database test in `packages/features/session-packs/services/SessionPackRedemptionService.integration-test.ts`: two simultaneous `take` calls on a purchase with one session left give one success and one `SessionPackNotUsable`; a failing `take` rolls back the surrounding transaction; the `CHECK` constraint rejects a direct over-increment
- [X] T051 [P] [US2] Booking-flow tests in `packages/features/bookings/lib/handleNewBooking/test/session-pack.test.ts`: pack booking is `paid: true` with no payment and one `IN_USE` row; requires-confirmation event type still waits for the host; pack-like keys in `metadata` and a body-supplied proof have no effect (FR-030); missing proof → refusal and nothing created; unticked pack → normal payment
- [X] T052 [P] [US2] Handler tests in `packages/trpc/server/routers/publicViewer/sessionPacks/listForBooker.handler.test.ts`: identical response shape for "not confirmed" and "no packs"; only usable purchases covering the event type; ordering soonest expiry first, no expiry last; `bookingUid` only for sessions booked with the confirmed email (FR-022)

### Implementation for User Story 2

**Email proof (plan.md slice 8)**

- [X] T053 [P] [US2] Create `PrismaSessionPackEmailConfirmationRepository` (create, findValidByBrowserTokenHash, deleteByEmail, deleteExpired, and the failure counter on data-model.md `SessionPackEmailCodeAttempt.failures` / `SessionPackEmailCodeAttempt.windowStartedAt`) in `packages/features/session-packs/repositories/PrismaSessionPackEmailConfirmationRepository.ts` with `di/SessionPackEmailConfirmationRepository.module.ts`, writing data-model.md `SessionPackEmailConfirmation.browserTokenHash`, `SessionPackEmailConfirmation.email`, `SessionPackEmailConfirmation.method`, `SessionPackEmailConfirmation.purchaseId`
- [X] T054 [US2] Create `SessionPackEmailProofService` (`resolveProof({ sessionUser, browserToken })` → confirmed emails with optional purchase scope; `requestCode` reusing `sendEmailVerificationByCode`; `confirmCode` reusing the existing check from research F8 behind the limits of research R8; creates an unscoped `CODE` confirmation) in `packages/features/session-packs/services/SessionPackEmailProofService.ts` with `di/SessionPackEmailProofService.module.ts` and `.container.ts`
- [X] T055 [US2] Create `apps/web/app/api/session-packs/email-confirmation/route.ts` per contracts/http-endpoints.md "Email confirmation" (sets or reuses the `cal_sp_ec` cookie with the listed attributes; 400, 429 and flag-off 404 responses)
- [X] T056 [US2] Add public procedure `requestEmailCode` (always `{ sent: true }`, sends regardless of whether the address holds a pack) under `packages/trpc/server/routers/publicViewer/sessionPacks/` and register it in its `_router.ts`

**Redemption (plan.md slice 9)**

- [X] T057 [P] [US2] Create `PrismaSessionPackUseRepository` (`createInUse`, `findInUseByBookingId`, `existsForBookingId`, `findUpcomingByPurchaseIds`; transaction client) in `packages/features/session-packs/repositories/PrismaSessionPackUseRepository.ts` with `di/SessionPackUseRepository.module.ts`, writing data-model.md `SessionPackUse.bookingId`, `SessionPackUse.bookingUid`, `SessionPackUse.bookerEmail`, `SessionPackUse.status`
- [X] T058 [US2] Extend `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `lockByUid(tx)` (`SELECT … FOR UPDATE`), `incrementUsedGuarded(tx)` (the guarded statement of research R1 step 3 on data-model.md `SessionPackPurchase.sessionsUsed`) and `findUsableByEmailAndEventTypeId` (buyer or member, data-model.md "Usable for booking")
- [X] T059 [US2] Create `SessionPackRedemptionService` with `assertUsable` (every FR-025 check, unlocked, one error for all causes) and `take(tx, …)` (lock, re-check, guarded increment, `SessionPackUse` row, `SESSION_TAKEN` audit; throws when no row is updated) in `packages/features/session-packs/services/SessionPackRedemptionService.ts` with `di/SessionPackRedemptionService.module.ts` and `.container.ts` (depends on T024, T054, T057, T058)
- [X] T060 [P] [US2] Add optional `sessionPackPurchaseUid` to `packages/features/bookings/lib/bookingCreateBodySchema.ts` and optional `sessionPackEmailProof` to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts` (data-model.md "Changes to existing types"; the API v1/v2 schemas are not touched)
- [X] T061 [US2] Add the optional `inTransaction(tx, created)` callback to `saveBooking` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, awaited inside the existing `$transaction` after the booking row exists and a no-op when absent
- [X] T062 [US2] In `packages/features/bookings/lib/service/RegularBookingService.ts`, when the request names a pack: call `assertUsable` right after `getPaymentAppData`, replace `paymentAppData` with a zero-price value, create the booking with `paid: true`, pass a callback calling `take`, and add `sessionPack: { packTitle, sessionsLeft }` to the result (research R1 steps 1–3); no code path runs when no pack is named (depends on T059–T061)
- [X] T063 [US2] In `apps/web/pages/api/book/event.ts`, resolve the caller's proof server-side (session and `cal_sp_ec` cookie via `SessionPackEmailProofService.resolveProof`) and pass it as `bookingMeta.sessionPackEmailProof`; never read it from the body

**Booker and labels (plan.md slice 10)**

- [X] T064 [US2] Create `SessionPackBookerService.listForBooker` (packs for a confirmed email and event type as `SessionPackForBookerDto[]`, with upcoming sessions) in `packages/features/session-packs/services/SessionPackBookerService.ts` with `di/SessionPackBookerService.module.ts` and `.container.ts`, and the public procedure `listForBooker` (`common` limiter per hashed IP) under `packages/trpc/server/routers/publicViewer/sessionPacks/`
- [X] T065 [P] [US2] Add `hasSessionPacks` (same for every visitor; false when the flag is off) to `packages/trpc/server/routers/publicViewer/event.handler.ts`
- [X] T066 [P] [US2] Create Booker components `UseSessionPack.tsx`, `EmailCodeStep.tsx`, `YourSessions.tsx` and hook `useSessionPackForBooker.ts` in `apps/web/modules/session-packs/booker/`, implementing each row of contracts/pages-emails-webhooks.md "Booker" except recurring and "Arrived from Manage pack"
- [X] T067 [US2] Mount the pack control in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`: hide price and payment step and label the button **Book with pack** while a pack is ticked, send `sessionPackPurchaseUid` with the booking request, and show the refusal message on HTTP 400
- [X] T068 [US2] Show "Paid with {title} · {n} left" on the confirmation and the **Paid with pack** label on the booking page in `apps/web/modules/bookings/views/bookings-single-view.tsx`, with title and balance only for a viewer whose browser confirmed the main booker's email or the signed-in pack owner (contracts/pages-emails-webhooks.md "Booking page")
- [X] T069 [US2] Add `paidWithSessionPack` to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and `packages/trpc/server/routers/viewer/bookings/getBookingDetails.handler.ts` (one batched existence lookup on `SessionPackUse`, no per-booking query) and render the label in `apps/web/modules/bookings/components/BookingList.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (FR-033)

**Emails and webhook field (FR-047, FR-051)**

- [X] T070 [P] [US2] Add optional `sessionPackPurchaseUid` to `CalendarEvent` in `packages/types/Calendar.d.ts`, set it in `packages/features/bookings/lib/service/RegularBookingService.ts` for pack bookings, and include it in the `BOOKING_CREATED`, `BOOKING_REQUESTED` and `BOOKING_RESCHEDULED` payloads built under `packages/features/webhooks/lib/` (absent for other bookings; nothing else about the pack; research R10)
- [X] T071 [US2] Create the booking-email block `packages/emails/src/components/PaidWithSessionPack.tsx` and resolve it per recipient in `packages/emails/email-manager.ts` exactly as the "Booking emails" rows of contracts/pages-emails-webhooks.md "Emails" (Manage link only when the main booker is the buyer; hosts get the title; other attendees the label only), with `packages/emails/src/components/PaidWithSessionPack.test.tsx` asserting what each recipient never receives (FR-040)
- [X] T072 [US2] Add every string used by T066–T069 and T071 to `packages/i18n/locales/en/common.json`

**Checkpoint**: Buy-and-book loop works; do not enable the flag on an instance before Phase 5 is merged

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

**Goal**: Rescheduling moves the session, cancelling (or declining, lapsing, requesting a reschedule) returns it exactly once, whichever route is taken.

**Independent Test**: quickstart.md scenario 3: book with a pack, reschedule three times (balance unchanged), cancel (balance +1), cancel again by another route (no change); decline a requires-confirmation pack booking (session returned).

### Tests for User Story 3 ⚠️

- [X] T073 [P] [US3] Unit tests in `packages/features/session-packs/services/SessionPackUseService.test.ts`: return is idempotent and never drives the used count below zero; move requires an `IN_USE` row, a future start and coverage of the new event type, and ignores purchase status and expiry (FR-036, FR-037); a move leaves the used count unchanged
- [X] T074 [P] [US3] Database test in `packages/features/session-packs/services/SessionPackUseService.integration-test.ts` driving every non-seated row of the research R2 call-site table (cancel by client and host, recurring remainder, decline single and recurring, request reschedule, reschedule that moves, reschedule that cannot move, managed-event cancellation, lapsed, orphaned) and asserting one return per booking, `sessionsUsed` equal to the count of `IN_USE` rows, and SC-006
- [X] T075 [P] [US3] Booking-flow tests in `packages/features/bookings/lib/handleNewBooking/test/session-pack-reschedule.test.ts`: reschedule of a pack booking needs no field and no proof and keeps the balance; reschedule of an already-returned or already-started pack booking does not inherit `paid` and requires a new session or normal payment (US3 acceptance scenario 4); reschedule to an event type the pack does not cover returns the original's session

### Implementation for User Story 3

- [X] T076 [US3] Extend `packages/features/session-packs/repositories/PrismaSessionPackUseRepository.ts` with `returnInUse(tx, { bookingId, seatReferenceUid?, reason })` (the `UPDATE … WHERE status = 'IN_USE' RETURNING` of research R2, setting data-model.md `SessionPackUse.returnReason` and `SessionPackUse.endedAt`) and `moveToBooking(tx, …)` (old row to `MOVED`, new `IN_USE` row with data-model.md `SessionPackUse.movedFromUseId`), and `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `decrementUsedGuarded(tx)`
- [X] T077 [US3] Create `SessionPackUseService` with `returnForBooking` and `moveOnReschedule` (audit `SESSION_RETURNED` / `SESSION_MOVED`; one indexed existence check and nothing else for bookings without a use row) in `packages/features/session-packs/services/SessionPackUseService.ts` with `di/SessionPackUseService.module.ts` and `.container.ts`
- [X] T078 [US3] Call `returnForBooking` from `packages/features/bookings/lib/handleCancelBooking.ts` for a single cancellation and for each future occurrence of a cancelled recurring remainder, only when the start time is in the future, next to the status write
- [X] T079 [US3] In the reschedule branch of `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, when the original has any `SessionPackUse` row: do not copy `paid` from the original; inside the transaction call `moveOnReschedule`, and when it cannot move, return the original's session if still held and not started (reason `RESCHEDULED_WITHOUT_MOVE`)
- [X] T080 [US3] In `packages/features/bookings/lib/service/RegularBookingService.ts`, skip the "original was paid, skip payment" shortcut (`bookingRequiresPayment`) for pack-origin originals: when the session can move, treat the new booking as pack-paid with no field or proof; otherwise handle it as a new booking under FR-025 or normal payment (research R2, F4)
- [X] T081 [P] [US3] Call `returnForBooking` (reason `REJECTED`, no start-time condition) for single and recurring declines in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`
- [X] T082 [P] [US3] Call `returnForBooking` (reason `RESCHEDULE_REQUESTED`) in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T083 [P] [US3] Call the return, with the method's own `tx`, from the managed-event cancellation method that writes `status: CANCELLED` in `packages/features/bookings/repositories/BookingRepository.ts`; keep the decision in the calling service if the repository would otherwise gain business logic — **Decision (implement run):** `cancelBookingForManagedEventReassignment` has no caller in this repository, so there is no calling service to hold the decision and the repository was left without pack logic; wire the return (or a move) in the caller when one exists.
- [X] T084 [US3] Extend `packages/features/session-packs/services/SessionPackMaintenanceService.ts` to return sessions of unconfirmed bookings whose start has passed (`LAPSED`) and of `IN_USE` rows whose booking row is gone (`BOOKING_DELETED`), and to log drift between `sessionsUsed` and the `IN_USE` count per purchase; report `returnedLapsed`, `returnedOrphaned`, `drift` from `apps/web/app/api/cron/session-packs/route.ts`

**Checkpoint**: Balance is conserved over any sequence of reschedules and cancellations

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A pack owner adds other hosts' publicly listed event types; each becomes bookable with the pack only after someone who manages it approves, and stops when approval is withdrawn.

**Independent Test**: quickstart.md scenario 4: `pro` adds one of `free`'s public event types (awaiting approval, pack booking refused), `free` approves at `/event-types/packs/requests` (existing holder can book at once, `free` sees "Paid with pack" but no Holders), `free` withdraws (new pack bookings refused, existing booking untouched).

### Tests for User Story 4 ⚠️

- [X] T085 [P] [US4] Unit tests in `packages/features/session-packs/services/SessionPackCoverageService.test.ts`: every transition in data-model.md `SessionPackEventType` "State transitions" and no other; `isCovered` is false for `PENDING`, `DECLINED`, `WITHDRAWN` and for `OWNER_MANAGED` once the owner loses manage rights; search returns only non-hidden user-owned event types with the public fields of research R6
- [X] T086 [P] [US4] Handler tests in `packages/trpc/server/routers/viewer/sessionPacks/coverage.handler.test.ts`: `coverage.decide` refused for a caller who cannot manage the event type; `coverage.listForMe` exposes pack title and owner only; an instructor with an approved event type gets `NOT_FOUND` from `holders.list` and every other owner procedure (US4 acceptance scenario 6)

### Implementation for User Story 4

- [X] T087 [US4] Extend `packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts` with `searchPublicEventTypes({ query, cursor })` (host name, username or title; the set `getEventTypesPublic` shows), `findByEventTypeIds`, and `updateStatus` writing data-model.md `SessionPackEventType.status`, `SessionPackEventType.decidedById`, `SessionPackEventType.decidedAt`
- [X] T088 [P] [US4] Create the Coverage requested email (pack title, owner, event type, link to `/event-types/packs/requests`; no holders) in `packages/emails/templates/session-pack-coverage-requested-email.ts` and `packages/emails/src/templates/SessionPackCoverageRequestedEmail.tsx`, and add `sendCoverageRequested` to `packages/features/session-packs/services/SessionPackNotificationService.ts`
- [X] T089 [US4] Extend `packages/features/session-packs/services/SessionPackCoverageService.ts`: `addEventType` saves a publicly listed event type the owner cannot manage as `PENDING` and notifies its managers (`NOT_FOUND` when not public and not manageable); owner can ask again from `DECLINED`/`WITHDRAWN`; `decide(coverageId, decision, actor)` guarded by `canManageEventType`; `listForManager`; `search` with the `core` limiter per user id; audit `COVERAGE_REQUESTED`, `COVERAGE_APPROVED`, `COVERAGE_DECLINED`, `COVERAGE_WITHDRAWN`, `COVERAGE_REMOVED`
- [X] T090 [US4] Add procedures `searchEventTypes`, `coverage.listForMe`, `coverage.decide` under `packages/trpc/server/routers/viewer/sessionPacks/`, register them in its `_router.ts`, and make `duplicate` recreate other hosts' rows as `PENDING` (contracts/trpc-api.md "Owner: Valid for", "Event type managers: consent")
- [X] T091 [US4] Add search and per-event-type state ("Awaiting approval", approved, declined, withdrawn, ask again) to `apps/web/modules/session-packs/components/ValidForPicker.tsx`
- [X] T092 [P] [US4] Create the requests view (approve, decline, withdraw) in `apps/web/modules/session-packs/views/session-pack-requests-view.tsx` with `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/packs/requests/page.tsx`
- [X] T093 [US4] Show the **Packs** navigation item also for users with coverage requests or approvals to manage in `apps/web/modules/shell/navigation/Navigation.tsx`, and add the strings of T088, T091, T092 to `packages/i18n/locales/en/common.json`

**Checkpoint**: One pack works across consenting hosts; no event type is covered without its manager's approval (SC-005)

---

## Phase 7: User Story 5 - Pack holder manages the pack and shares it (Priority: P2)

**Goal**: The Manage pack link shows the pack and its sessions, lets the holder add up to five members and remove them, and starts a booking with the pack pre-selected and no code step.

**Independent Test**: quickstart.md scenario 5: open the link from the purchase email, add five members (sixth refused, buyer emailed each time), use **Book with this pack** as a member, and get the standard not-found page for a made-up token.

### Tests for User Story 5 ⚠️

- [X] T094 [P] [US5] Unit tests in `packages/features/session-packs/services/SessionPackManageService.test.ts`: lookup only by token hash; sixth member refused under concurrency; member email cannot be the buyer's (data-model.md `SessionPackMember.email`); removal deletes that address's confirmations and leaves bookings; buyer emailed on add and remove, member never
- [X] T095 [P] [US5] Route test in `apps/web/app/api/session-packs/manage/book/route.test.ts`: 303 with a confirmation scoped to that purchase and valid per data-model.md `SessionPackEmailConfirmation.expiresAt` for `MANAGE_LINK`; one identical 404 for unknown token, email not on the purchase, and event type not covered; the scoped proof cannot list or spend any other purchase

### Implementation for User Story 5

- [X] T096 [US5] Extend `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `findByManageTokenHash` (pack, buyer, members, all uses with booking start, event type and host) and `addMember(tx)` / `removeMember(tx)` under the purchase row lock, honouring the limit stated under data-model.md `SessionPackMember` constraints and `SessionPackMember.email`
- [X] T097 [P] [US5] Create the Pack members changed email (who was added or removed, Manage pack link; buyer only) in `packages/emails/templates/session-pack-members-changed-email.ts` and `packages/emails/src/templates/SessionPackMembersChangedEmail.tsx`, and add `sendMembersChanged` to `packages/features/session-packs/services/SessionPackNotificationService.ts`
- [X] T098 [US5] Create `SessionPackManageService` (`getByToken`, `addMember`, `removeMember`; audit `MEMBER_ADDED` / `MEMBER_REMOVED` with actor type `MANAGE_LINK`; `core` limiter on misses per hashed IP) in `packages/features/session-packs/services/SessionPackManageService.ts` with `di/SessionPackManageService.module.ts` and `.container.ts`
- [X] T099 [US5] Add public procedures `manage.get`, `manage.addMember`, `manage.removeMember` under `packages/trpc/server/routers/publicViewer/sessionPacks/` and register them in its `_router.ts` (contracts/trpc-api.md "Public"; never return the token or its hash)
- [X] T100 [US5] Add `createManageLinkConfirmation` (method `MANAGE_LINK`, scoped by data-model.md `SessionPackEmailConfirmation.purchaseId`) to `packages/features/session-packs/services/SessionPackEmailProofService.ts` and create `apps/web/app/api/session-packs/manage/book/route.ts` per contracts/http-endpoints.md
- [X] T101 [US5] Create the Manage pack view and `MembersList.tsx` in `apps/web/modules/session-packs/views/session-pack-manage-view.tsx` and `apps/web/modules/session-packs/components/MembersList.tsx`, with `apps/web/app/(use-page-wrapper)/payment/pack/[token]/page.tsx` sending `noindex, nofollow` and `Referrer-Policy: no-referrer` and the standard not-found page for unknown tokens (FR-041)
- [X] T102 [US5] Handle arrival from Manage pack in `apps/web/modules/session-packs/booker/UseSessionPack.tsx` (`sessionPack=<purchaseUid>` prefilled: no code step, list limited to that pack, pre-selected) and add the strings of T097 and T101 to `packages/i18n/locales/en/common.json`

**Checkpoint**: Holders see and share their pack without an account

---

## Phase 8: User Story 6 - Host looks after holders (Priority: P3)

**Goal**: The pack's owner lists purchases, adds a holder manually, closes a purchase, adjusts sessions with a note, corrects the buyer email and replaces the Manage pack link; nobody else can.

**Independent Test**: quickstart.md scenario 6: add a holder (active at once, email sent), adjust without a note and below the used count (both refused), close (new bookings refused, upcoming bookings listed), replace the link (old one stops working).

### Tests for User Story 6 ⚠️

- [X] T103 [P] [US6] Unit tests in `packages/features/session-packs/services/SessionPackPurchaseService.holders.test.ts`: manual add is `ACTIVE` with source `MANUAL` and data-model.md `SessionPackPurchase.pricePaid` for manual; adjust refused without a note, below used, or above the ceiling of data-model.md `SessionPackPurchase.sessionsTotal`; close is terminal and keeps bookings; correcting the buyer email drops the old address's confirmations and issues a new link; replacing the link invalidates the old hash
- [X] T104 [P] [US6] Handler tests in `packages/trpc/server/routers/viewer/sessionPacks/holders.handler.test.ts`: every `holders.*` procedure answers `NOT_FOUND` for a non-owner, including a host whose event type the pack covers (US6 acceptance scenario 4); `replaceManageLink` never returns the link

### Implementation for User Story 6

- [X] T105 [US6] Extend `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `findManyByPackIdIncludeMembersAndUses({ cursor, status })`, `createManual`, `close` (sets data-model.md `SessionPackPurchase.closedAt`, `SessionPackPurchase.status`), `updateSessionsTotalGuarded` (guarded against `SessionPackPurchase.sessionsUsed`), `updateBuyerEmail`, `replaceManageToken`, and `findUpcomingBookingsByPurchaseId`
- [X] T106 [US6] Add `addManually`, `close`, `adjustSessions`, `correctBuyerEmail`, `replaceManageLink` and `listHolders` to `packages/features/session-packs/services/SessionPackPurchaseService.ts`, each loading the specific pack and checking its owner (FR-045), with audit actions `PURCHASE_ADDED_MANUALLY`, `PURCHASE_CLOSED`, `SESSIONS_ADJUSTED` (data-model.md `SessionPackAudit.note`), `BUYER_EMAIL_CORRECTED`, `MANAGE_LINK_REPLACED`, and re-sending Pack purchased with the new link where contracts/pages-emails-webhooks.md says so
- [X] T107 [US6] Add procedures `holders.list`, `holders.addManually`, `holders.close`, `holders.adjustSessions`, `holders.correctBuyerEmail`, `holders.replaceManageLink` under `packages/trpc/server/routers/viewer/sessionPacks/` and register them in its `_router.ts` (contracts/trpc-api.md "Owner: Holders")
- [X] T108 [US6] Create `apps/web/modules/session-packs/components/HoldersTable.tsx` (buyer, members, used and left, expiry, status, each use with its booking; add holder, close, adjust with note, correct email, replace link) and mount it as the **Holders** tab in `apps/web/modules/session-packs/views/session-pack-form-view.tsx`; add its strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Day-to-day support of holders needs no database access

---

## Phase 9: User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

**Goal**: A recurring booking takes one session per occurrence and never more occurrences than sessions left; on seated events each seat takes, returns and moves its own session.

**Independent Test**: quickstart.md scenario 7: with five sessions left a weekly event offers at most five occurrences and ends at zero; two seats paid by two packs, cancelling one seat returns only that pack's session.

### Tests for User Story 7 ⚠️

- [X] T109 [P] [US7] Tests in `packages/features/bookings/lib/service/RecurringBookingService.session-pack.test.ts`: a request for more occurrences than sessions left is refused before anything is created (US7 acceptance scenario 2); when the pack runs out mid-series the loop stops, created occurrences stay, and the response reports created and refused occurrences
- [X] T110 [P] [US7] Database test in `packages/features/session-packs/services/SessionPackSeats.integration-test.ts`: two seats on one booking paid by two purchases; cancelling one seat returns only that seat's session; last attendee leaving returns the remaining one; attendee seat reschedule and owner merge move by seat with balances unchanged

### Implementation for User Story 7

- [X] T111 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, when a pack is named: refuse the whole request if occurrences exceed sessions left, stop the loop on the first `SessionPackNotUsable`, and report created and refused occurrences (research R1 "Recurring"); resolve the proof in `apps/web/pages/api/book/recurring-event.ts` as T063 does
- [X] T112 [P] [US7] Cap the occurrence count at sessions left while a pack is ticked on a recurring event type in `apps/web/modules/session-packs/booker/YourSessions.tsx` and the occurrence input it controls in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`
- [X] T113 [US7] Add the optional `inTransaction(tx, created)` callback to `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, pass from `packages/features/bookings/lib/service/RegularBookingService.ts` a callback that calls `take` with the new seat's reference, and make `take` write data-model.md `SessionPackUse.seatReferenceUid`; `Booking.paid` is not used as the pack signal for seated events (research R1 "Seats")
- [X] T114 [P] [US7] Return only the cancelled seat's session in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`
- [X] T115 [P] [US7] Return the remaining session when the last attendee leaves in `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts`
- [X] T116 [P] [US7] Move the seat's session in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`
- [X] T117 [P] [US7] Move each seat's session in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`, and assert in T110 that `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` needs no change (same booking row)

**Checkpoint**: Recurring and seated flows obey the same invariants as single bookings

---

## Phase 10: User Story 8 - Balance reminders (Priority: P3)

**Goal**: The buyer gets one Pack running low email when one session is left and one Pack expiring email seven days before expiry with sessions unused.

**Independent Test**: quickstart.md scenario 8: book down to one session (one email, not repeated the same day after cancel and rebook); set an expiry six days out and call the cron route twice (one email).

### Tests for User Story 8 ⚠️

- [X] T118 [P] [US8] Unit tests in `packages/features/session-packs/services/SessionPackNotificationService.test.ts` and `packages/features/session-packs/services/SessionPackMaintenanceService.test.ts`: running low sent only when a take leaves exactly one session and at most once per UTC day (data-model.md `SessionPackPurchase.lowBalanceEmailSentAt`); expiring sent once (data-model.md `SessionPackPurchase.expiringEmailSentAt`) and never for empty, closed or no-expiry purchases; a failed send never undoes a booking

### Implementation for User Story 8

- [X] T119 [P] [US8] Create the Pack running low and Pack expiring emails in `packages/emails/templates/session-pack-running-low-email.ts`, `packages/emails/templates/session-pack-expiring-email.ts`, `packages/emails/src/templates/SessionPackRunningLowEmail.tsx`, `packages/emails/src/templates/SessionPackExpiringEmail.tsx`, with their strings in `packages/i18n/locales/en/common.json`
- [X] T120 [US8] Extend `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `markLowBalanceEmailSentIfNotToday` and `markExpiringEmailSentIfUnset` (guarded updates returning whether a row changed) and `findExpiringWithinDays`
- [X] T121 [US8] Add `sendRunningLow` and `sendExpiring` to `packages/features/session-packs/services/SessionPackNotificationService.ts`, call `sendRunningLow` after commit from the pack branch of `packages/features/bookings/lib/service/RegularBookingService.ts` when the take leaves one session, and send Pack expiring plus delete expired email confirmations from `packages/features/session-packs/services/SessionPackMaintenanceService.ts`, reporting `expiringEmails` from the cron route

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Proof of the success criteria and checks that span stories (plan.md slice 17)

- [X] T122 [P] Stress test for SC-003 in `packages/features/session-packs/services/SessionPackStress.integration-test.ts`: at least 1,000 simultaneous and repeated book, cancel and reschedule attempts; no purchase ever exceeds its total and every pack-paid booking holds exactly one session
- [X] T123 [P] Security test for SC-004 and FR-026 in `packages/features/session-packs/services/SessionPackAccess.integration-test.ts`: with a holder's email and purchase uid but neither mailbox nor Manage link, every public procedure and route returns no pack information and zero bookings are made
- [X] T124 [P] Flag-off test in `packages/features/session-packs/lib/assertSessionPacksEnabled.integration-test.ts`: with `session-packs` off every router answers `NOT_FOUND`, the new routes 404, a booking naming a pack is refused, existing bookings are untouched and balances are intact when it is turned on again (quickstart.md scenario 9)
- [X] T125 [P] Playwright suite with the mock payment app in `apps/web/playwright/session-packs.e2e.ts`: create and sell, book with a code, reschedule and cancel, coverage approval, Manage pack and members, holders actions; run only when E2E is asked for — **Note (implement run):** written, not run; selectors follow the contract labels and need a pass against the real UI.
- [X] T126 [P] Show the number of active purchases as a warning in the delete-account dialog in `apps/web/modules/settings/my-account/profile-view.tsx` (research R12), with its string in `packages/i18n/locales/en/common.json`
- [X] T127 Run `yarn type-check:ci --force`, `yarn biome check --write .`, and the commands under quickstart.md "Automated checks" (including the existing `packages/features/bookings/lib/handleNewBooking/test` suite, which must stay green); fix everything they report — **Note (implement run):** `type-check:ci --force` 9/9 green; Biome applied to new files only (existing files that were already unformatted at HEAD were not reformatted); unit and DB suites green.
- [ ] T128 Walk through `specs/001-session-packs/quickstart.md` manual scenarios 1–9 on a local instance and record any deviation as a failing test before fixing it — **Not done (implement run):** no local instance was started and nothing was exercised in a browser; automated checks only (T127).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 gates merging, not local work
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories. T005 → T006 → T007 → T008 are sequential (one schema file, then its migration)
- **US1 (Phase 3)**: After Foundational
- **US2 (Phase 4)**: After US1 (needs a pack, a purchase and `SessionPackCoverageService.isCovered`)
- **US3 (Phase 5)**: After US2. Must be merged before the flag is enabled anywhere (research F4)
- **US4 (Phase 6)**: After US1; its bookings checks rely on US2
- **US5 (Phase 7)**: After US2 (email proof, Booker control)
- **US6 (Phase 8)**: After US1; the "booking refused after close" check relies on US2
- **US7 (Phase 9)**: After US2 and US3 (take, return and move primitives)
- **US8 (Phase 10)**: After US2 (running low) and the cron from US1 (expiring)
- **Polish (Phase 11)**: After the stories it exercises; T122–T124 need US1–US3 at least

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3 ─→ US7
                            │       ├→ US5
                            │       └→ US8
                            ├→ US4 (bookable once US2 exists)
                            └→ US6 (refusal after close once US2 exists)
```

US4, US5, US6 and US8 are independent of one another. US2 depends on US1 because nothing can be spent before it is sold; this is inherent to the feature, not an ordering choice.

### Within Each User Story

- Tests are written first and fail before the implementation they cover
- Repositories before services, services before tRPC procedures and routes, those before views
- Tasks naming the same file are sequential even across stories: `PrismaSessionPackPurchaseRepository.ts` (T035, T058, T076, T096, T105, T120), `RegularBookingService.ts` (T062, T070, T080, T113, T121), `createBooking.ts` (T061, T079), `SessionPackNotificationService.ts` (T037, T088, T097, T121), `SessionPackMaintenanceService.ts` (T046, T084, T121), the two `sessionPacks/_router.ts` files, and `packages/i18n/locales/en/common.json`

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T009–T013 alongside the schema chain T005–T008
- US1: tests T016–T020; T021–T023; providers T030–T034 and email T036; pages T042–T045 once T041 exists
- US2: tests T048–T052; T053 and T057; T060, T065, T066 and T070 alongside the service work
- US3: tests T073–T075; call sites T081–T083 once T077 exists
- US7: seat call sites T114–T117 once T113 exists
- After US2: US4, US5, US6 and US8 can be staffed in parallel with US3

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for pack definitions in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit tests for checkout and activation in packages/features/session-packs/services/SessionPackPurchaseService.test.ts"
Task: "Handler tests in packages/trpc/server/routers/viewer/sessionPacks/sessionPacks.handler.test.ts"

# Payment providers and helpers together:
Task: "Implement the Stripe provider in packages/app-store/stripepayment/lib/SessionPackCheckout.ts"
Task: "Implement the mock provider in packages/app-store/mock-payment-app/lib/SessionPackCheckout.ts"
Task: "Implement the PayPal provider in packages/app-store/paypal/lib/SessionPackCheckout.ts"
Task: "Create Manage-token helpers in packages/features/session-packs/lib/manageToken.ts"
```

## Parallel Example: User Story 3

```bash
# Once SessionPackUseService (T077) exists, the independent call sites together:
Task: "Call returnForBooking for declines in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts"
Task: "Call returnForBooking in packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts"
Task: "Call the return from the managed-event cancellation in packages/features/bookings/repositories/BookingRepository.ts"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): **STOP and VALIDATE** with quickstart.md scenario 1; packs can be sold and tracked
3. Phase 4 (US2) and Phase 5 (US3) together make the smallest version that is safe to switch on: buy, book, move and return. Validate with quickstart.md scenarios 2 and 3 and T122–T124 before enabling `session-packs` on any instance

US1 alone is demonstrable but spends nothing; US1 + US2 without US3 leaks sessions on reschedule. The suggested MVP scope for enabling the flag is therefore US1 + US2 + US3.

### Incremental Delivery

Everything merges behind the disabled flag, one plan.md delivery slice per draft pull request:

| plan.md slice | Tasks |
|---------------|-------|
| 1 | T001–T011, T013 |
| 2 | T012, T014, T015, T022–T024 |
| 3 | T016, T019, T021, T025, T026 |
| 4 | T027–T029, T045 |
| 5 | T017, T018, T020, T030–T032, T034, T035, T038–T040 |
| 6 | T033 |
| 7 | T036, T037, T041–T044, T046, T047 |
| 8 | T049, T052–T056, T064 |
| 9 | T048, T050, T051, T057–T063 |
| 10 | T065–T069, T072 |
| 11 | T073–T084 |
| 12 | T085–T093 |
| 13 | T094–T102 |
| 14 | T103–T108 |
| 15 | T109–T117 |
| 16 | T070, T071, T118–T121 |
| 17 | T122–T128 |

A slice that exceeds the pull-request limits is split further along task boundaries; the order stays.

### Parallel Team Strategy

1. Together: Setup, Foundational, US1
2. One developer on US2 then US3 (same booking files); a second on US4 and US6 (owner side)
3. After US2: a third on US5 and US8; US7 follows US3

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Existing booking files get named hooks that are no-ops when no pack is involved; the existing booking test suites stay green in every slice (plan.md "Risks")
- Open points that need a human answer are listed in research.md "Open points for review"; none is resolved by these tasks
- Commit after each task or logical group, with conventional commit messages
- Stop at any checkpoint to validate the story independently
