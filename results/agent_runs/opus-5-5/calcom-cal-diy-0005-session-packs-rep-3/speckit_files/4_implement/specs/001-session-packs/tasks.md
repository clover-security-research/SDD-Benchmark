---

description: "Task list for Session Packs — sell sessions in bundles"
---

# Tasks: Session Packs — sell sessions in bundles

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the plan (Constitution Check G12, `agents/rules/testing-coverage-requirements.md`) requires ≥ 80% coverage for new code, and quickstart.md names the test suites that must pass. Decision (no one available to ask): each story gets its tests first, written to fail before the implementation tasks in that story.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The plan's "Delivery slices (PR order)" are noted on each phase; keep every PR under 500 lines and 10 code files (split a phase into several PRs where needed).

**Field constraints**: `data-model.md` is the canonical source for field rules. Tasks cite fields as `data-model.md` `Entity.field` instead of repeating the rules.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names the exact file path(s)

## Path Conventions

Yarn/Turbo monorepo (plan.md → Project Structure):

- Domain slice: `packages/features/session-packs/{repositories,services,lib,di}/`
- DTOs: `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/` (authed), `packages/trpc/server/routers/publicViewer/sessionPacks/` (public)
- Payment adapters: `packages/app-store/<app>/lib/PackCheckoutService.ts`
- Web UI: `apps/web/modules/session-packs/`, pages under `apps/web/app/`
- Strings: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and slice skeleton (plan slice 1, flag part)

- [X] T001 Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts` and `"session-packs": false` to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts` (research R16)
- [X] T002 [P] Create the feature-flag seed migration `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql` inserting `('session-packs', false, 'OPERATIONAL', …) ON CONFLICT ("slug") DO NOTHING`, following `agents/rules/data-prisma-feature-flags.md`
- [X] T003 [P] Create the empty slice folders `packages/features/session-packs/{repositories,services,lib,di}/` and `apps/web/modules/session-packs/{views,components,hooks}/` per plan.md → Source Code
- [X] T004 [P] Add a server helper `isSessionPacksEnabled()` wrapping `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")` in `packages/features/session-packs/lib/isSessionPacksEnabled.ts`, used by every router, page, route and booking integration (research R16)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, error codes, base DTOs, base repositories, audit and DI wiring that every story uses (plan slices 1–2). Needs reviewer sign-off on the schema before merge (plan G15).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add enums `PackCoverageStatus`, `PackPurchaseStatus`, `PackPurchaseSource`, `PackRedemptionStatus`, `PackAuditAction`, `PackAuditActorType` (data-model.md → Enums) to `packages/prisma/schema.prisma`
- [X] T006 Add model `SessionPack` to `packages/prisma/schema.prisma` with fields, relations and indexes per `data-model.md` SessionPack.uid, SessionPack.ownerId, SessionPack.title, SessionPack.slug, SessionPack.description, SessionPack.sessions, SessionPack.price, SessionPack.currency, SessionPack.validityDays, SessionPack.paymentAppSlug, SessionPack.paymentCredentialId, SessionPack.maxPurchasesPerEmail, SessionPack.archivedAt (DB-level parts: types, nullability, `onDelete`, `@@unique([ownerId, slug])`, `@@index([ownerId, archivedAt])`; value ranges are enforced in Zod/services)
- [X] T007 Add model `PackCoverage` to `packages/prisma/schema.prisma` per `data-model.md` PackCoverage.packId, PackCoverage.eventTypeId, PackCoverage.status, PackCoverage.decidedByUserId, PackCoverage.decidedAt, with `@@unique([packId, eventTypeId])` and `@@index([eventTypeId, status])`
- [X] T008 Add model `PackPurchase` to `packages/prisma/schema.prisma` per `data-model.md` PackPurchase.uid, PackPurchase.packId (Restrict), PackPurchase.buyerName, PackPurchase.buyerEmail, PackPurchase.manageCodeHash, PackPurchase.status, PackPurchase.source, PackPurchase.sessionsTotal, PackPurchase.sessionsUsed, PackPurchase.validityDays, PackPurchase.amount, PackPurchase.currency, PackPurchase.paymentAppSlug, PackPurchase.paymentCredentialId, PackPurchase.externalPaymentId, PackPurchase.activatedAt, PackPurchase.expiresAt, PackPurchase.closedAt, PackPurchase.closedByUserId, PackPurchase.refundFlaggedAt, PackPurchase.runningLowEmailSentAt, PackPurchase.expiringEmailSentAt, with `@@unique([paymentAppSlug, externalPaymentId])` and the three `@@index` entries listed there
- [X] T009 Add models `PackMember`, `PackRedemption`, `PackAdjustment`, `PackAuditEntry` to `packages/prisma/schema.prisma` per `data-model.md` PackMember.purchaseId, PackMember.name, PackMember.email; PackRedemption.purchaseId (Restrict), PackRedemption.bookingId, PackRedemption.attendeeId, PackRedemption.recurringEventId, PackRedemption.bookerEmail, PackRedemption.status, PackRedemption.carriedOverFromId, PackRedemption.returnReason; PackAdjustment.purchaseId, PackAdjustment.delta, PackAdjustment.note, PackAdjustment.actorUserId (Restrict); PackAuditEntry.purchaseId, PackAuditEntry.action, PackAuditEntry.actorType, PackAuditEntry.actorUserId, PackAuditEntry.actorEmail, PackAuditEntry.bookingId (plain Int, not an FK), PackAuditEntry.sessionsUsedBefore, PackAuditEntry.sessionsUsedAfter, PackAuditEntry.note, PackAuditEntry.data, plus their indexes
- [X] T010 Add back-relations to `User`, `EventType`, `Booking`, `Attendee` and `Credential` in `packages/prisma/schema.prisma` per data-model.md → Changes to existing models (no new columns on `Booking`; `Payment` unchanged)
- [X] T011 Generate migration `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql` (`yarn prisma migrate dev --create-only`) and append raw SQL for the `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")` on `data-model.md` PackPurchase.sessionsUsed and the partial unique index `UNIQUE ("bookingId", COALESCE("attendeeId", 0)) WHERE status = 'USED'` on `data-model.md` PackRedemption.bookingId / PackRedemption.attendeeId; then run `yarn prisma generate`
- [X] T012 [P] Add `ErrorCode` entries `SessionPackNotUsable`, `SessionPackVerificationRequired`, `SessionPackHasPurchases`, `SessionPackPurchaseLimitReached`, `SessionPackMemberLimitReached` (plan G7) to `packages/lib/errorCodes.ts`, and map them to HTTP status / tRPC codes where `ErrorWithCode` is converted (`packages/lib/errors.ts` or the existing mapping used by `errorConversionMiddleware`)
- [X] T013 [P] Create string-literal status unions and Zod schemas `SessionPackDto`, `SessionPackWithCoverageDto` in `packages/lib/dto/SessionPackDto.ts` per data-model.md → DTOs (no Prisma enums; `archived` derived from `data-model.md` SessionPack.archivedAt)
- [X] T014 [P] Create `PackPurchaseDto`, `PackPurchaseWithRedemptionsDto`, `PackAuditEntryDto` Zod schemas in `packages/lib/dto/PackPurchaseDto.ts` per data-model.md → DTOs (`sessionsLeft` = `data-model.md` PackPurchase.sessionsTotal − PackPurchase.sessionsUsed; `expired` derived from PackPurchase.expiresAt; never include PackPurchase.manageCodeHash)
- [X] T015 [P] Create append-only `PrismaPackAuditRepository` (`create(tx?, data)`, `findByPurchaseId`) in `packages/features/session-packs/repositories/PrismaPackAuditRepository.ts`, writing `data-model.md` PackAuditEntry.action, PackAuditEntry.actorType, PackAuditEntry.actorEmail (lower-cased), PackAuditEntry.data; no update/delete methods
- [X] T016 [P] Create `PrismaSessionPackRepository` base (findById, findByOwnerAndSlug, listByOwner, create/update with coverage rows, delete, `select` only) in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts`
- [X] T017 [P] Create `PrismaPackPurchaseRepository` base (findByUid, findByManageCodeHash, create, conditional `updateMany` helpers accepting an optional `tx`) in `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`; credential lookups select only `id`, `appId`, `app.dirName` (never `key`)
- [X] T018 [P] Create `PrismaPackRedemptionRepository` skeleton (tx-aware constructor/method signatures only) in `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts`
- [X] T019 Create `SessionPackAuditService` (`record(tx, { purchaseId, action, actor, bookingId?, before, after, note?, data? })`) in `packages/features/session-packs/services/SessionPackAuditService.ts`
- [X] T020 Create DI tokens in `packages/features/session-packs/di/tokens.ts`, spread them into `DI_TOKENS` in `packages/features/di/tokens.ts`, and add repository modules `packages/features/session-packs/di/{SessionPackRepository,PackPurchaseRepository,PackRedemptionRepository,PackAuditRepository}.module.ts` following `packages/features/hashedLink/di/`
- [X] T021 [P] Add `SessionPackAuditService.module.ts` and `SessionPackAuditService.container.ts` in `packages/features/session-packs/di/`
- [X] T022 [P] Unit tests for `SessionPackAuditService` and the audit repository surface (no update/delete) in `packages/features/session-packs/services/SessionPackAuditService.test.ts`
- [X] T023 [P] Add shared i18n keys used across stories (`session_packs`, `packs`, `session_pack_cant_be_used` = "This pack can't be used for this booking.", `session_pack_verify_email`, `paid_with_pack`, `paid_with_pack_badge`, `book_with_pack`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Schema migrated, types generated, base repositories and audit available — user stories can start

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host creates, edits, duplicates, archives and deletes packs; a client buys one on the public sales page through the host's payment app; the purchase activates only on a verified, matching payment; the buyer gets a "Pack purchased" email with a Manage pack link; hosts can add a holder manually (plan slices 2–5).

**Independent Test**: Quickstart scenarios 1–6: create a pack covering an own event type, buy it with mock-payment-app, check ACTIVE status, `sessionsTotal`, `expiresAt`, the email and its `/packs/m/<code>` link; abandoned checkout stays pending; amount mismatch is not activated; per-email limit refuses a second buy; delete refused once purchased.

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementation

- [X] T024 [P] [US1] Unit tests for `SessionPackService` (create/update validation, slug uniqueness, duplicate slug `-copy[-n]` and PENDING reset for other hosts' coverage, archive/unarchive, delete refused with `SessionPackHasPurchases`, owner-only access) in `packages/features/session-packs/services/SessionPackService.test.ts`
- [X] T025 [P] [US1] Unit tests for `SessionPackCoverageService` (own event type → APPROVED, other host → PENDING, team/managed/hidden rejected, search returns ≤ 20 public personal event types) in `packages/features/session-packs/services/SessionPackCoverageService.test.ts`
- [X] T026 [P] [US1] Unit tests for `SessionPackPurchaseService` (startCheckout snapshots, per-email limit case-insensitive incl. 24 h stale-pending exclusion, confirmCheckout activates once on duplicate calls, mismatch stays pending + `PAYMENT_MISMATCH` audit, manual holder active at once, pack not purchasable when archived/credential null/no usable coverage) in `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`
- [X] T027 [P] [US1] Unit tests for `manageCode` (128-bit base64url, stored hash = sha256) in `packages/features/session-packs/lib/manageCode.test.ts`
- [X] T028 [P] [US1] Unit tests for the mock pack checkout adapter (paid, pending, configurable mismatching amount) in `packages/app-store/mock-payment-app/lib/PackCheckoutService.test.ts`
- [X] T029 [P] [US1] tRPC handler tests for `viewer.sessionPacks` pack procedures (flag off → NOT_FOUND, non-owner → FORBIDDEN, delete → CONFLICT `session_pack_has_purchases`) in `packages/trpc/server/routers/viewer/sessionPacks/sessionPacks.handler.test.ts`
- [X] T030 [P] [US1] tRPC handler tests for `salesPage`, `startCheckout`, `purchaseStatus` (archived → NOT_FOUND, `pack_unavailable`, `purchase_limit_reached`, rate limit → TOO_MANY_REQUESTS, no buyer data in `purchaseStatus`) in `packages/trpc/server/routers/publicViewer/sessionPacks/checkout.handler.test.ts`

### Implementation for User Story 1

- [X] T031 [P] [US1] Create `SessionPackForSalesPageDto` (public fields, usable coverage grouped by host with name and avatar, `purchasable`) in `packages/lib/dto/SessionPackForSalesPageDto.ts`
- [X] T032 [P] [US1] Create `IPackCheckoutService`, `PackCheckoutCreateInput`, `PackCheckoutResult`, `PackCheckoutStatus` in `packages/types/PackCheckoutService.d.ts` exactly as contracts/http-routes-and-checkout.md §4
- [X] T033 [P] [US1] Implement `manageCode.ts` (`generateManageCode()` via `randomBytes(16)` base64url, `hashManageCode()` via sha256) in `packages/features/session-packs/lib/manageCode.ts` for `data-model.md` PackPurchase.manageCodeHash (research R19)
- [X] T034 [P] [US1] Implement pure predicates `isCoverageUsable`, `isPackPurchasable` in `packages/features/session-packs/lib/usability.ts` per `data-model.md` PackCoverage.status, SessionPack.archivedAt, SessionPack.paymentCredentialId (usable = APPROVED and event type not hidden)
- [X] T035 [US1] Add pack + coverage query methods (coverage rows with event type owner public fields, `searchPublicPersonalEventTypes(query, limit 20)`, `countPurchases(packId)`, `listPurchasableByOwnerUsername`) to `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts`
- [X] T036 [US1] Implement `SessionPackService` (list, get, create, update, duplicate, archive, delete guard, owner checks with `ErrorWithCode.Factory.Forbidden`, payment-app and currency validation against installed apps that have an adapter) in `packages/features/session-packs/services/SessionPackService.ts`, validating `data-model.md` SessionPack.title, SessionPack.slug, SessionPack.description, SessionPack.sessions, SessionPack.price, SessionPack.currency, SessionPack.validityDays, SessionPack.paymentAppSlug, SessionPack.maxPurchasesPerEmail; at least one covered event type (FR-002) and at most 50 (contract `eventTypeIds` max 50)
- [X] T037 [US1] Implement `SessionPackCoverageService` (`searchEventTypes`, `syncCoverage(pack, eventTypeIds)` creating rows APPROVED for own and PENDING for others, re-adding REVOKED/DECLINED → PENDING, removal deletes the row) in `packages/features/session-packs/services/SessionPackCoverageService.ts` per `data-model.md` PackCoverage.eventTypeId (personal event types only) and PackCoverage.status
- [X] T038 [P] [US1] Implement mock adapter `BuildPackCheckoutService` in `packages/app-store/mock-payment-app/lib/PackCheckoutService.ts`
- [X] T039 [P] [US1] Implement Stripe adapter `BuildPackCheckoutService` (Checkout Session in `payment` mode on `stripeAccount: stripe_user_id`, metadata `purchaseUid`; `retrieveCheckout` reads `payment_status`, `amount_total`, `currency`, charge `refunded`) in `packages/app-store/stripepayment/lib/PackCheckoutService.ts`
- [X] T040 [P] [US1] Implement PayPal adapter `BuildPackCheckoutService` (order with `custom_id = "pack:<uid>"`; `retrieveCheckout` captures an APPROVED order idempotently with `PayPal-Request-Id = purchaseUid`) in `packages/app-store/paypal/lib/PackCheckoutService.ts`
- [X] T041 [US1] Create the hand-written adapter map `packCheckoutServices` keyed by `app.dirName` in `packages/app-store/_utils/payments/packCheckoutServices.ts` (not a `*.generated.ts` file)
- [X] T042 [US1] Add purchase methods (`createPending` inside a serializable count-then-insert, `countActiveOrPendingByEmail` excluding pending > 24 h, `activateIfPending` conditional `updateMany` setting activatedAt/expiresAt, `createActiveManual`, `setExternalPaymentId`, credential lookup with `key` used only by the adapter factory) to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`
- [X] T043 [US1] Implement `SessionPackPurchaseService` (`startCheckout`, `confirmCheckout`, `addManualHolder`) in `packages/features/session-packs/services/SessionPackPurchaseService.ts`: snapshot `data-model.md` PackPurchase.sessionsTotal, PackPurchase.validityDays, PackPurchase.amount, PackPurchase.currency, PackPurchase.paymentAppSlug, PackPurchase.paymentCredentialId; store PackPurchase.buyerEmail lower-cased and trimmed and validate PackPurchase.buyerName; apply the per-email limit from SessionPack.maxPurchasesPerEmail; compute PackPurchase.expiresAt with native `Date` arithmetic; activate per the PackPurchase.status transitions (paid AND amount AND upper-cased currency match); write `PURCHASE_ACTIVATED` / `PURCHASE_CREATED_MANUALLY` / `PAYMENT_MISMATCH` audit entries; send the email only from the winning activation
- [X] T044 [P] [US1] Add `PackPurchasedEmail` React template in `packages/emails/src/templates/PackPurchasedEmail.tsx` and its email class `packages/emails/templates/pack-purchased-email.ts` following `no-show-fee-charged-email.ts`
- [X] T045 [US1] Create `packages/emails/session-pack-email-service.ts` with `sendPackPurchasedEmail({ buyer, pack, sessionsTotal, expiresAt, manageUrl })` (FR-033)
- [X] T046 [US1] Add DI modules and containers for `SessionPackService`, `SessionPackCoverageService`, `SessionPackPurchaseService` in `packages/features/session-packs/di/`
- [X] T047 [US1] Create authed router `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` with handler/schema pairs `list`, `get`, `paymentApps`, `create`, `update`, `duplicate`, `archive`, `delete`, `searchEventTypes` (`ZSessionPackInput` per contracts/trpc-session-packs-authed.md; flag check → NOT_FOUND) following `viewer/ooo`
- [X] T048 [US1] Add `holders.addManual` handler/schema (`{ packId, buyerName, buyerEmail }` → `PackPurchaseDto`) to `packages/trpc/server/routers/viewer/sessionPacks/` (FR-011, US1-7)
- [X] T049 [US1] Register the router: `sessionPacks: sessionPacksRouter` in `packages/trpc/server/routers/viewer/_router.tsx`, endpoint `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`, and `"sessionPacks"` in `ENDPOINTS` in `packages/trpc/react/shared.ts`
- [X] T050 [US1] Create public procedures `salesPage`, `startCheckout`, `purchaseStatus` (rate limited per IP hash and email hash via `checkRateLimitAndThrowError`; `purchaseStatus` re-runs `confirmCheckout` at most once per 10 s) in `packages/trpc/server/routers/publicViewer/sessionPacks/` and mount `sessionPacks` in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T051 [P] [US1] Add checkout return route (calls `confirmCheckout(purchase)`, 302 to `/<owner>/packs/<slug>?purchase=<uid>`, rate limited per IP, ignores other params) in `apps/web/app/api/session-packs/checkout/return/route.ts`
- [X] T052 [P] [US1] Add checkout cancel route (redirect to the sales page with `?cancelled=1`) in `apps/web/app/api/session-packs/checkout/cancel/route.ts`
- [X] T053 [US1] Add the PayPal webhook pack branch for `CHECKOUT.ORDER.APPROVED` with `custom_id` starting `pack:` in `packages/app-store/paypal/api/webhook.ts`, calling an activation function injected through a `packages/lib` registry (`packages/lib/session-packs/packCheckoutActivation.ts`) registered by features, so app-store does not import features
- [X] T054 [P] [US1] Build the pack form component (fields per `ZSessionPackInput`, payment-app picker from `paymentApps`, **Valid for** picker using `searchEventTypes` with a pending-approval badge) in `apps/web/modules/session-packs/components/PackForm.tsx`
- [X] T055 [P] [US1] Build `packs-listing-view.tsx` (tabs **Packs**, **Holders**, **Included in other packs**; Packs tab lists packs with edit/duplicate/archive/delete and the "archive instead" prompt on `session_pack_has_purchases`; other tabs are placeholders filled by US4/US7) in `apps/web/modules/session-packs/views/packs-listing-view.tsx`
- [X] T056 [US1] Build `pack-edit-view.tsx` (new and edit) in `apps/web/modules/session-packs/views/pack-edit-view.tsx`
- [X] T057 [US1] Add authed pages `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` and `apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx` with session, flag (`notFound()`) and ownership checks in `page.tsx` (never `layout.tsx`)
- [X] T058 [US1] Add the `session-packs` navigation item (`href: "/packs"`, icon `package`, shown only when the user has an installed payment app) in `apps/web/modules/shell/navigation/Navigation.tsx`
- [X] T059 [P] [US1] Build `pack-sales-view.tsx` (title, description markdown, price, sessions, validity, covered event types grouped by host with avatar; name/email form → `startCheckout` redirect; "currently unavailable" state; `?purchase=` success/pending polling of `purchaseStatus`; `?cancelled=1` notice) in `apps/web/modules/session-packs/views/pack-sales-view.tsx`
- [X] T060 [US1] Add the public sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` (flag check, `notFound()` for missing/archived); verify `/<user>/packs` still resolves an event type with slug `packs` and add `apps/web/app/(booking-page-wrapper)/[user]/packs/page.tsx` if needed (research R12)
- [X] T061 [US1] Add the **Packs** tab (shown when the user has ≥ 1 non-archived purchasable pack) to `apps/web/modules/users/views/users-public-view.tsx` and its server data loader (FR-006)
- [X] T062 [US1] Add all US1 UI strings (pack form labels, sales page, checkout states, `session_pack_purchase_limit_reached` "You've already bought this pack", archive prompt, "Pack purchased" email copy) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Packs can be created and bought; MVP sellable without booking integration

---

## Phase 4: User Story 2 - Client books with a pack using their verified email (Priority: P1)

**Goal**: The Booker verifies the email with the existing one-time code, lists usable packs, books with **Book with pack** (no payment, `paid = true`), and spends exactly one session atomically with booking creation (plan slices 6–7).

**Independent Test**: Quickstart scenarios 7–10 and the concurrency smoke test: verify email, panel pre-selects the pack, booking has no payment and `paid = true`, balance drops by 1, confirmation/email show "Paid with … · N left", webhook carries `sessionPackPurchaseUid`; two concurrent last-session bookings → exactly one succeeds.

### Tests for User Story 2 ⚠️

- [X] T063 [P] [US2] Unit tests for `SessionPackAccessTokenService` (issue/verify, expiry 60 min, wrong purpose, tampered signature, lower-cased email) in `packages/features/session-packs/services/SessionPackAccessTokenService.test.ts`
- [X] T064 [P] [US2] Unit tests for `SessionPackEligibilityService` (each FR-018 failure → `SessionPackNotUsable` with the same message: closed, pending, expired, out of sessions, uncovered, PENDING/REVOKED coverage, hidden event type, email not buyer/member) in `packages/features/session-packs/services/SessionPackEligibilityService.test.ts`
- [X] T065 [P] [US2] Unit tests for `SessionPackBookerService.listForBooker` (pending purchases excluded, covering packs first then earliest expiry, `preselectedPurchaseUid`, no members/manage code in output, member sees pack) in `packages/features/session-packs/services/SessionPackBookerService.test.ts`
- [X] T066 [P] [US2] Unit tests for `SessionPackRedemptionService.redeemInTransaction` (conditional increment, throw on 0 rows, redemption row written, audit `REDEEMED` in tx) in `packages/features/session-packs/services/SessionPackRedemptionService.test.ts`
- [X] T067 [P] [US2] tRPC handler tests for `verifyEmail` (identical `invalid_code` for emails with and without packs, rate limit) and `listForBooker` (no/expired/other-email token → UNAUTHORIZED) in `packages/trpc/server/routers/publicViewer/sessionPacks/booker.handler.test.ts`
- [X] T068 [P] [US2] Booking-scenario tests (pack booking skips payment and sets `paid = true`; refused without token, with another email's token, with flag off; requires-confirmation booking keeps PENDING and uses a session; limits/minimum notice still apply; guests gain no access; webhook payload includes `sessionPackPurchaseUid`) in `packages/features/bookings/lib/handleNewBooking/test/session-packs.test.ts`
- [X] T069 [P] [US2] DB-backed concurrency test (two parallel bookings on the last session → exactly one succeeds; reconciliation passes) in `packages/features/session-packs/services/redeem.concurrency.integration-test.ts`

### Implementation for User Story 2

- [X] T070 [P] [US2] Create `PackPurchaseForBookerDto` in `packages/lib/dto/PackPurchaseForBookerDto.ts` per data-model.md → DTOs (never members or manage code)
- [X] T071 [P] [US2] Implement `SessionPackAccessTokenService` (HMAC-SHA256 with `CALENDSO_ENCRYPTION_KEY` via `node:crypto`, payload `{ email, purpose: "session-pack", iat, exp }`, constant-time compare) in `packages/features/session-packs/services/SessionPackAccessTokenService.ts` (research R5)
- [X] T072 [US2] Add Booker lookup methods (`findActiveUnexpiredByBuyerOrMemberEmail` using the `buyerEmail,status` and `PackMember.email` indexes, `findUsableByUidForEmail`, upcoming `USED` redemptions with booking start, event type title, host name) to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`, matching on `data-model.md` PackPurchase.buyerEmail and PackMember.email (both lower-cased)
- [X] T073 [US2] Implement `redeemInTransaction(tx, { purchaseId, bookingId, attendeeId?, bookerEmail, count })` in `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts` (conditional `updateMany` on `data-model.md` PackPurchase.status, PackPurchase.expiresAt, PackPurchase.sessionsUsed ≤ sessionsTotal − count; insert rows with PackRedemption.status = USED and PackRedemption.bookerEmail lower-cased)
- [X] T074 [US2] Implement `SessionPackEligibilityService.assertUsable({ purchaseUid, email, eventTypeId, count })` using `lib/usability.ts` with a `Set` of usable event type ids in `packages/features/session-packs/services/SessionPackEligibilityService.ts` (FR-018; single `SessionPackNotUsable` error message for every cause)
- [X] T075 [US2] Implement `SessionPackBookerService.listForBooker(token, eventTypeId)` in `packages/features/session-packs/services/SessionPackBookerService.ts` (FR-016 ordering and pre-selection)
- [X] T076 [US2] Implement `SessionPackRedemptionService.redeemInTransaction` (calls repository, throws `ErrorWithCode(ErrorCode.SessionPackNotUsable)` when 0 rows, writes `REDEEMED` audit in the tx, returns post-commit info `{ sessionsLeft, title, manageUrlForBooker }`) in `packages/features/session-packs/services/SessionPackRedemptionService.ts`
- [X] T077 [US2] Add DI modules/containers for `SessionPackAccessTokenService`, `SessionPackEligibilityService`, `SessionPackBookerService`, `SessionPackRedemptionService` in `packages/features/session-packs/di/`
- [X] T078 [US2] Add public procedures `verifyEmail` (calls `verifyCodeUnAuthenticated`, issues token; rate limits `sessionPacks.verify:<emailHash>` and `sessionPacks.verify.ip:<ipHash>`) and `listForBooker` (rate limit `sessionPacks.lookup:<ipHash>`) in `packages/trpc/server/routers/publicViewer/sessionPacks/`
- [X] T079 [US2] Add optional `sessionPackPurchaseUid` and `sessionPackToken` to `packages/features/bookings/lib/bookingCreateBodySchema.ts` (booking-integration §1)
- [X] T080 [US2] Integrate packs in `packages/features/bookings/lib/service/RegularBookingService.ts`: flag check, token verification against `lower(responses.email)` (→ `SessionPackVerificationRequired`), early `assertUsable`, skip `handlePayment`, set `paid = true`, accept the pack token as equivalent booker email proof when the event type requires verification, pass redemption input to `saveBooking`, add `sessionPackPurchaseUid` to `BOOKING_CREATED` / `BOOKING_REQUESTED` webhook data, send post-commit side effects best-effort
- [X] T081 [US2] Call `SessionPackRedemptionService.redeemInTransaction(tx, …)` inside `saveBooking`'s `prisma.$transaction` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`
- [X] T082 [P] [US2] Add optional `sessionPackPurchaseUid?: string` to `EventPayloadType` in `packages/features/webhooks/lib/sendPayload.ts` (FR-038, non-breaking)
- [X] T083 [P] [US2] Add optional `sessionPack?: { title; sessionsLeft; manageUrl? }` to `CalendarEvent` in `packages/types/Calendar.d.ts`
- [X] T084 [US2] Render the "Paid with pack" row instead of the price row in `packages/emails/src/templates/BaseScheduledEmail.tsx`; set `manageUrl` only on the booker's own email copy (FR-034)
- [X] T085 [US2] Show the "Paid with <pack> · N left" block (loaded server-side from the `USED` redemption, no manage link) in `apps/web/modules/bookings/views/bookings-single-view.tsx` and its server data loader
- [X] T086 [P] [US2] Add the `sessionPack` slice (`token`, `tokenEmail`, `selectedPurchaseUid`, `packs`; cleared when the email changes; memory only) to `packages/features/bookings/Booker/store.ts`
- [X] T087 [P] [US2] Add `acceptsSessionPacks` (boolean, ≥ 1 usable coverage, flag on) to the public event payload used by the Booker (event type public data loader under `packages/features/eventtypes/` or `apps/web/modules/bookings/`, wherever the Booker's event query is built)
- [X] T088 [P] [US2] Create hook `useSessionPackVerification` (send code via `sendVerifyEmailCode`, submit via `sessionPacks.verifyEmail`, then `listForBooker`) in `apps/web/modules/session-packs/hooks/useSessionPackVerification.ts`
- [X] T089 [US2] Build the **Your sessions** panel (pack list, "Use a session from this pack" checkbox, upcoming sessions, select another or none) in `apps/web/modules/bookings/components/BookEventForm/SessionPacksPanel.tsx`
- [X] T090 [US2] Wire the panel into `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`: "Have a pack? Verify your email to use it" affordance reusing `VerifyCodeDialog`, hide price/payment when a pack is selected, submit label `book_with_pack`, send `sessionPackPurchaseUid` + `sessionPackToken`, skip the second verification when the pack token already proves the email (FR-013, FR-039 embed)
- [X] T091 [US2] Add US2 UI strings (verify affordance, panel copy "{{title}} — {{left}} of {{total}} left, valid until {{date}}", upcoming sessions, verification errors) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 deliver the core value: buy a pack and book with it safely

---

## Phase 5: User Story 3 - Reschedule and cancel without losing a session (Priority: P1)

**Goal**: Reschedules carry the session over; cancels, rejections and Request reschedule return it exactly once on every path; rescheduled bookings only inherit `paid` while a `USED` redemption exists (plan slice 8).

**Independent Test**: Quickstart scenarios 11–13: book, reschedule twice, cancel → sessions used 1 → 1 → 1 → 0 with audit REDEEMED, CARRIED_OVER ×2, RETURNED; Request reschedule returns the session and the rebook is not free; reject returns the session.

### Tests for User Story 3 ⚠️

- [X] T092 [P] [US3] Unit tests for `returnForBooking` (idempotent second call, decrement by rows changed, expired/closed purchase still returned) and `carryOverInTransaction` (balance unchanged, `carriedOverFromId` set) in `packages/features/session-packs/services/SessionPackRedemptionService.returns.test.ts`
- [X] T093 [P] [US3] Unit tests for `SessionPackReconciliationService.verify` in `packages/features/session-packs/services/SessionPackReconciliationService.test.ts`
- [X] T094 [P] [US3] Booking-scenario tests for cancel (single and series, cancel twice returns once) in `packages/features/bookings/lib/handleCancelBooking/test/session-packs.test.ts`
- [X] T095 [P] [US3] Booking-scenario tests for reschedule carry-over (new booking `paid`, same purchase, original cancel returns nothing; reschedule of a booking on an expired pack succeeds; no `paid` inheritance after the redemption was RETURNED) in `packages/features/bookings/lib/handleNewBooking/test/session-packs-reschedule.test.ts`
- [X] T096 [P] [US3] Handler tests for reject (single/series) and request reschedule returning the session in `packages/trpc/server/routers/viewer/bookings/session-packs-returns.handler.test.ts`
- [X] T097 [P] [US3] Unit test asserting hitpay provider-driven cancels never touch a pack booking (pack bookings have no provider payment) in `packages/app-store/hitpay/lib/sessionPacks.test.ts`
- [X] T098 [P] [US3] DB-backed reconciliation scenarios (book → reschedule ×2 → cancel; racing cancel paths) in `packages/features/session-packs/services/returns.reconciliation.integration-test.ts`

### Implementation for User Story 3

- [X] T099 [US3] Add `returnUsedByBooking(tx, { bookingId, attendeeId?, reason })` (`updateMany` USED → RETURNED with `data-model.md` PackRedemption.returnReason, then decrement `data-model.md` PackPurchase.sessionsUsed by the count) and `carryOver(tx, { fromBookingId, toBookingId, attendeeId? })` (USED → CARRIED_OVER plus new USED row with PackRedemption.carriedOverFromId) to `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts`
- [X] T100 [US3] Implement `returnForBooking`, `returnForBookings`, `carryOverInTransaction` (no expiry/status/coverage re-checks, FR-028; `RETURNED` / `CARRIED_OVER` audit entries in the same tx) in `packages/features/session-packs/services/SessionPackRedemptionService.ts`
- [X] T101 [P] [US3] Implement `SessionPackReconciliationService.verify(purchaseId)` (sessionsUsed = count(USED, RESERVED) + Σ `data-model.md` PackAdjustment.delta, within bounds) in `packages/features/session-packs/services/SessionPackReconciliationService.ts`
- [X] T102 [P] [US3] Define `ISessionPackSessionReturner` (`returnForBookings(bookingIds, reason)`) and a module-level registry with a no-op default in `packages/lib/session-packs/ISessionPackSessionReturner.ts`
- [X] T103 [US3] Register the features implementation in `packages/features/session-packs/lib/returnForBookings.ts` and import it from server entry points that can run app-store reschedule code (contracts/booking-integration §3)
- [X] T104 [US3] In `packages/features/bookings/lib/handleNewBooking/createBooking.ts`: on reschedule, call `carryOverInTransaction` in the same transaction that cancels the original; inherit `paid` only when the original has a `USED` redemption (research R9)
- [X] T105 [US3] In `packages/features/bookings/lib/service/RegularBookingService.ts`: skip payment for a reschedule only when the original still has a `USED` redemption (not merely `originalRescheduledBooking.paid`); no token needed for carry-over
- [X] T106 [US3] Call `returnForBooking(s)` with reason `cancelled` after the status write for single and series cancels in `packages/features/bookings/lib/handleCancelBooking.ts`
- [X] T107 [P] [US3] Call `returnForBookings` with reason `rejected` after REJECTED status writes (single and series) in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`
- [X] T108 [P] [US3] Call `returnForBooking` with reason `reschedule_requested` in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T109 [P] [US3] Call `returnForBookings` with reason `cancelled` in `packages/features/credentials/handleDeleteCredential.ts` (defence in depth)
- [X] T110 [P] [US3] Call the `packages/lib` returner with reason `reschedule_requested` in `packages/app-store/vital/lib/reschedule.ts` and `packages/app-store/wipemycalother/lib/reschedule.ts`
- [X] T111 [US3] Treat managed-event reassignment as a carry-over at the callers of `BookingRepository.cancelBookingForManagedEventReassignment` (locate with `rg cancelBookingForManagedEventReassignment packages/features`)

**Checkpoint**: All P1 stories done; bookkeeping is exact across reschedule/cancel/reject

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

**Goal**: Other hosts approve, decline or revoke inclusion of their event types; approved coverage is usable at once by existing holders; instructors see "Paid with pack" in Bookings without holder data (plan slice 4 follow-up).

**Independent Test**: Quickstart scenarios 14–16: coordinator adds `free`'s event type → PENDING, booking refused; `free` approves → booking allowed and labelled in `free`'s Bookings; `free` cannot open Holders; revoke → new pack bookings refused, existing booking kept.

### Tests for User Story 4 ⚠️

- [X] T112 [P] [US4] Unit tests for coverage decisions (only event-type owner can decide; PENDING→APPROVED/DECLINED, APPROVED→REVOKED; invalid transitions → BAD_REQUEST; no holder data in requests) in `packages/features/session-packs/services/SessionPackCoverageService.decisions.test.ts`
- [X] T113 [P] [US4] tRPC handler tests for `coverageRequests` and `decideCoverage` in `packages/trpc/server/routers/viewer/sessionPacks/coverage.handler.test.ts`
- [X] T114 [P] [US4] Booking-scenario test: cross-host booking refused while PENDING/after REVOKE, allowed after APPROVE, existing bookings untouched in `packages/features/bookings/lib/handleNewBooking/test/session-packs-coverage.test.ts`

### Implementation for User Story 4

- [X] T115 [P] [US4] Create `PackCoverageRequestDto` (pack title, pack owner name, event type, status; no holder data) in `packages/lib/dto/PackCoverageRequestDto.ts`
- [X] T116 [US4] Add `listByEventTypeOwner(userId, status?)` and `updateDecision(coverageId, status, decidedByUserId)` to `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts`, writing `data-model.md` PackCoverage.status, PackCoverage.decidedByUserId, PackCoverage.decidedAt
- [X] T117 [US4] Implement `listCoverageRequests` and `decideCoverage` (state machine per `data-model.md` PackCoverage.status transitions; caller must own the event type) in `packages/features/session-packs/services/SessionPackCoverageService.ts`
- [X] T118 [US4] Add `coverageRequests` and `decideCoverage` handler/schema pairs to `packages/trpc/server/routers/viewer/sessionPacks/` and the router
- [X] T119 [US4] Build the **Included in other packs** tab with approve/decline/revoke actions in `apps/web/modules/session-packs/components/CoverageRequestsTab.tsx` and mount it in `apps/web/modules/session-packs/views/packs-listing-view.tsx`
- [X] T120 [US4] Select `packRedemptions: { where: { status: "USED" }, select: { id: true } }` in the bookings list query (`packages/trpc/server/routers/viewer/bookings/get.handler.ts` or the repository it uses) and expose a boolean `paidWithPack`
- [X] T121 [US4] Render the "Paid with pack" badge (`paid_with_pack_badge`) in `apps/web/components/booking/BookingListItem.tsx`
- [X] T122 [US4] Add US4 UI strings (coverage tab, approve/decline/revoke, pending badge) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Multi-practitioner packs work with consent

---

## Phase 7: User Story 5 - Holder shares the pack and checks the balance (Priority: P2)

**Goal**: The Manage pack page shows balance, expiry, members and sessions; the holder adds up to 5 members, removes them, replaces the link, and opens the Booker with the pack pre-selected (plan slice 10, manage part).

**Independent Test**: Quickstart scenarios 17–19: add a member who verifies and books with the shared pack; sixth member refused; new link invalidates the old one and is emailed to the buyer only.

### Tests for User Story 5 ⚠️

- [X] T123 [P] [US5] Unit tests for `SessionPackManageService` (get by code hash, add member limit 5 under concurrency, `member_exists`, `member_is_buyer`, closed purchase refused, remove member keeps redemptions, replaceLink invalidates old hash and emails buyer, `HOLDER` audit entries) in `packages/features/session-packs/services/SessionPackManageService.test.ts`
- [X] T124 [P] [US5] tRPC handler tests for `manage.get`, `manage.addMember`, `manage.removeMember`, `manage.replaceLink` (all mutations, wrong code → NOT_FOUND, per-IP rate limit, new code never returned) in `packages/trpc/server/routers/publicViewer/sessionPacks/manage.handler.test.ts`

### Implementation for User Story 5

- [X] T125 [US5] Add member methods (`countMembers`, `addMember` in a tx that locks the purchase row via a no-op update, `removeMember`, `replaceManageCodeHash`) to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`, per `data-model.md` PackMember.name, PackMember.email (lower-cased, must differ from PackPurchase.buyerEmail), PackMember.purchaseId and PackPurchase.manageCodeHash
- [X] T126 [US5] Implement `SessionPackManageService` (`get`, `addMember`, `removeMember`, `replaceLink`) with `SessionPackMemberLimitReached` and `MEMBER_ADDED` / `MEMBER_REMOVED` / `MANAGE_LINK_REPLACED` audit entries in `packages/features/session-packs/services/SessionPackManageService.ts`; members are never emailed (FR-029)
- [X] T127 [P] [US5] Add `PackManageLinkEmail` template `packages/emails/src/templates/PackManageLinkEmail.tsx`, class `packages/emails/templates/pack-manage-link-email.ts`, and `sendPackManageLinkEmail` in `packages/emails/session-pack-email-service.ts`
- [X] T128 [US5] Add DI module/container for `SessionPackManageService` in `packages/features/session-packs/di/`
- [X] T129 [US5] Add `manage.get`, `manage.addMember`, `manage.removeMember`, `manage.replaceLink` procedures (code in body only) in `packages/trpc/server/routers/publicViewer/sessionPacks/`
- [X] T130 [US5] Build `pack-manage-view.tsx` (balance, expiry, members add/remove ≤ 5, past and upcoming sessions with booking links, **Book with this pack** links to `/<owner>/<eventSlug>?pack=<purchaseUid>`, **Get a new link**) in `apps/web/modules/session-packs/views/pack-manage-view.tsx`
- [X] T131 [US5] Add page `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` (flag check, `Referrer-Policy: no-referrer`, `robots: noindex`)
- [X] T132 [US5] Pre-select `?pack=<purchaseUid>` in the Booker only after verification and only if `listForBooker` returns it, in `apps/web/modules/session-packs/hooks/useSessionPackVerification.ts` and `apps/web/modules/bookings/components/BookEventForm/SessionPacksPanel.tsx` (US5-7)
- [X] T133 [US5] Add US5 UI strings (manage page, members, link replacement email) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Shared family packs and self-service balance work

---

## Phase 8: User Story 6 - Recurring and seated bookings (Priority: P3)

**Goal**: Each recurring occurrence and each seat uses one session; series are all-or-nothing; seat removal returns only that seat's session; seat reschedules carry over (plan slices 8–9).

**Independent Test**: Quickstart scenarios 20–21: with 4 left, the Booker caps at 4 and all 4 use one session; a crafted 5-occurrence request creates nothing; two seats from two packs, cancelling one restores only that pack.

### Tests for User Story 6 ⚠️

- [X] T134 [P] [US6] Unit tests for `reserveInTransaction`, `convertReservation`, `releaseReservations`, lazy release of RESERVED rows older than 15 min in `packages/features/session-packs/services/SessionPackRedemptionService.recurring.test.ts`
- [X] T135 [P] [US6] Booking-scenario tests for recurring series (cap, refusal of oversize series with nothing created, mid-series failure releases everything) in `packages/features/bookings/lib/handleNewBooking/test/session-packs-recurring.test.ts`
- [X] T136 [P] [US6] Seat tests (two packs on two seats, cancel one seat returns only that seat's session, seat reschedule and combine carry over) in `packages/features/bookings/lib/handleSeats/test/session-packs-seats.test.ts`
- [X] T137 [P] [US6] DB-backed concurrency test (recurring + single racing on the same purchase) in `packages/features/session-packs/services/recurring.concurrency.integration-test.ts`

### Implementation for User Story 6

- [X] T138 [US6] Add `reserve(tx, { purchaseId, count, recurringEventId, bookerEmail })`, `convertReservation(tx, { recurringEventId, bookingId })`, `releaseReservations(recurringEventId)`, `releaseStaleReservations(tx, purchaseId, olderThan)` to `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts`, using `data-model.md` PackRedemption.recurringEventId, PackRedemption.status (RESERVED transitions), PackRedemption.bookingId (null only while RESERVED)
- [X] T139 [US6] Implement `reserveInTransaction`, `convertInTransaction`, `releaseReservations` and lazy stale release (called at the start of redeem, reserve and lookup) with `RESERVED` / `RESERVATION_RELEASED` audit entries in `packages/features/session-packs/services/SessionPackRedemptionService.ts`
- [X] T140 [US6] Add the two optional pack fields to the recurring booking input and implement reserve → per-occurrence convert → `finally` release-and-cancel in `packages/features/bookings/lib/service/RecurringBookingService.ts` (research R7)
- [X] T141 [US6] Convert a reservation instead of incrementing when the occurrence carries a `recurringEventId` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`
- [X] T142 [US6] Redeem per seat (`attendeeId` = seat attendee, token email = seat attendee email) inside the transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`
- [X] T143 [US6] Return the seat's session (reason `seat_removed`, with `attendeeId`) before the attendee delete in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`
- [X] T144 [P] [US6] Carry the redemption over with the attendee in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` (before `lastAttendeeDeleteBooking`)
- [X] T145 [P] [US6] Carry redemptions over in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`
- [X] T146 [US6] Cap the recurring occurrence input at the selected pack's `sessionsLeft` in the Booker (`apps/web/modules/bookings/components/BookEventForm/SessionPacksPanel.tsx` and the occurrence input component it controls via the Booker store)
- [X] T147 [US6] Add US6 UI strings (occurrence cap hint) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Recurring and seated pack bookings are exact

---

## Phase 9: User Story 7 - Host manages holders (Priority: P3)

**Goal**: **Packs → Holders** lists purchases with members and redemptions; the owner adjusts sessions with a note, closes purchases, sees payment mismatches and refund flags (plan slice 10).

**Independent Test**: Quickstart scenario 22: adjust −2 with a note, close; audit shows actor, note, before and after; the pack is refused in the Booker afterwards; out-of-range adjustment refused; another host gets FORBIDDEN.

### Tests for User Story 7 ⚠️

- [X] T148 [P] [US7] Unit tests for `listHolders` (owner-only, cursor pagination at 100), `adjust` (bounds, mandatory note, `ADJUSTED` audit with before/after), `close` (already closed → BAD_REQUEST), `refreshPaymentStatus` refund flag in `packages/features/session-packs/services/SessionPackPurchaseService.holders.test.ts`
- [X] T149 [P] [US7] tRPC handler tests for `holders.list`, `holders.get`, `holders.adjust`, `holders.close` (non-owner FORBIDDEN, `adjustment_out_of_range`) in `packages/trpc/server/routers/viewer/sessionPacks/holders.handler.test.ts`

### Implementation for User Story 7

- [X] T150 [US7] Add `listByOwnerPaginated({ ownerId, packId?, status?, search?, cursor, limit })` with members and redemptions (booking uid, start, event type title, host name), `applyAdjustment(tx, …)` (conditional on `data-model.md` PackAdjustment.delta keeping PackPurchase.sessionsUsed within bounds; inserts PackAdjustment.note, PackAdjustment.actorUserId), `close` (sets PackPurchase.closedAt, PackPurchase.closedByUserId, PackPurchase.status = CLOSED), `setRefundFlagged` (PackPurchase.refundFlaggedAt) to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`
- [X] T151 [US7] Implement `listHolders`, `getHolder` (with audit), `adjust`, `close`, `refreshPaymentStatus` (rate limited, sets refund flag via `retrieveCheckout`, never changes status) with `ADJUSTED` / `CLOSED` / `REFUND_FLAGGED` audit in `packages/features/session-packs/services/SessionPackPurchaseService.ts`
- [X] T152 [US7] Add `holders.list`, `holders.get`, `holders.adjust`, `holders.close` handler/schema pairs to `packages/trpc/server/routers/viewer/sessionPacks/` and the router
- [X] T153 [US7] Add the PayPal webhook refund branch (`PAYMENT.CAPTURE.REFUNDED` / `PAYMENT.CAPTURE.REVERSED` for `pack:` orders → injected refund-flag function) in `packages/app-store/paypal/api/webhook.ts` and the registry in `packages/lib/session-packs/packCheckoutActivation.ts`
- [X] T154 [US7] Build the **Holders** tab (filters, search, cursor pagination, purchase detail with members, redemptions with booking links, audit, mismatch and refund badges, adjust dialog with mandatory note, close action) in `apps/web/modules/session-packs/components/HoldersTab.tsx` and mount it in `apps/web/modules/session-packs/views/packs-listing-view.tsx`
- [X] T155 [US7] Add US7 UI strings (holders table, adjust/close dialogs, refund and mismatch labels) to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Reminder emails (FR-035, no single story), end-to-end, security and release checks (plan slice 11)

- [X] T156 [P] Unit tests for `SessionPackReminderService` (running-low claimed once at 1 left; expiring claimed once 7 days before with sessions remaining; batches of 100) in `packages/features/session-packs/services/SessionPackReminderService.test.ts`
- [X] T157 [P] Add `PackRunningLowEmail` and `PackExpiringEmail` templates in `packages/emails/src/templates/` with classes `packages/emails/templates/pack-running-low-email.ts` and `packages/emails/templates/pack-expiring-email.ts`, and sender functions in `packages/emails/session-pack-email-service.ts`
- [X] T158 Add `claimRunningLowEmail` / `claimExpiringEmail` (conditional `updateMany` where the sent-at field is null) and `findExpiringBatch` (uses `@@index([status, expiresAt])`) to `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`, per `data-model.md` PackPurchase.runningLowEmailSentAt and PackPurchase.expiringEmailSentAt
- [X] T159 Implement `SessionPackReminderService` (`onRedeemed` after commit, `sendExpiringReminders`) in `packages/features/session-packs/services/SessionPackReminderService.ts`, plus DI module/container, and call `onRedeemed` from the post-commit step in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T160 Add cron route `apps/web/app/api/cron/sessionPackReminders/route.ts` (`CRON_API_KEY` guard copied from `apps/web/app/api/cron/bookingReminder/route.ts`, flag check) and daily workflow `.github/workflows/cron-sessionPackReminders.yml` copied from `cron-bookingReminder.yml`
- [X] T161 [P] Playwright happy path (create pack → buy with mock-payment-app → verify email → book with pack → cancel) in `apps/web/playwright/session-packs.e2e.ts`
- [X] T162 [P] Security tests for SC-005/SC-006 (listForBooker without/expired/other-email token, booking with no/other token, verifyEmail rate limit identical body, non-owner holders FORBIDDEN) in `packages/trpc/server/routers/publicViewer/sessionPacks/security.handler.test.ts`
- [X] T163 [P] Flag-off tests (nav hidden, pages `notFound()`, routers NOT_FOUND, booking with `sessionPackPurchaseUid` refused) in `packages/features/session-packs/lib/isSessionPacksEnabled.test.ts`
- [X] T164 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn test` and the `VITEST_MODE=integration` suite listed in `specs/001-session-packs/quickstart.md`; fix all failures
- [X] T165 Walk through manual scenarios 1–24 and the concurrency smoke test in `specs/001-session-packs/quickstart.md`
- [X] T166 Confirm every PR slice stays under 500 lines / 10 code files and that no query selects `credential.key` outside the checkout adapters (`rg "key: true" packages/features/session-packs packages/app-store/*/lib/PackCheckoutService.ts`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories (schema + `yarn prisma generate` first)
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; needs an ACTIVE purchase to test end to end, which US1 provides (tests can seed purchases directly, so implementation can start in parallel with US1)
- **US3 (Phase 5)**: depends on US2 (redemptions must exist to return or carry over)
- **US4 (Phase 6)**: depends on US1 (coverage rows) and US2 (eligibility uses coverage status); independent of US3
- **US5 (Phase 7)**: depends on US1 (manage code) and US2 (Booker panel for `?pack=`); independent of US3/US4
- **US6 (Phase 8)**: depends on US2 and US3 (seat removal and series release use returns)
- **US7 (Phase 9)**: depends on US1; adjust/close are verifiable against US2 bookings; independent of US3–US6
- **Polish (Phase 10)**: reminders depend on US2 (redeem hook) and US1 (emails); E2E depends on US1–US3

### Story completion order

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US3 ─▶ US6
                            │        ├─▶ US4
                            │        └─▶ US5
                            └─▶ US7
                                        all ─▶ Polish
```

### Within Each User Story

- Tests first (must fail), then DTOs/repositories, then services, then DI, then tRPC/routes, then UI, then strings
- Files edited by several tasks (`PrismaPackPurchaseRepository.ts`, `PrismaPackRedemptionRepository.ts`, `SessionPackRedemptionService.ts`, `createBooking.ts`, `RegularBookingService.ts`, `common.json`) are edited sequentially, never in parallel

### Parallel Opportunities

- Phase 1: T002, T003, T004 after T001
- Phase 2: T012–T018 in parallel once T011 has generated types; T021–T023 in parallel after T020
- US1: all tests T024–T030; T031–T034; adapters T038–T040; emails T044; routes T051–T052; views T054, T055, T059
- US2: tests T063–T069; T070, T071; T082, T083, T086, T087, T088
- US3: tests T092–T098; T101, T102; call sites T107–T110
- US4, US5, US7 can be built by different people in parallel once US1 and US2 are done

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T024 SessionPackService tests in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "T026 SessionPackPurchaseService tests in packages/features/session-packs/services/SessionPackPurchaseService.test.ts"
Task: "T028 mock adapter tests in packages/app-store/mock-payment-app/lib/PackCheckoutService.test.ts"

# Payment adapters together:
Task: "T038 mock adapter in packages/app-store/mock-payment-app/lib/PackCheckoutService.ts"
Task: "T039 Stripe adapter in packages/app-store/stripepayment/lib/PackCheckoutService.ts"
Task: "T040 PayPal adapter in packages/app-store/paypal/lib/PackCheckoutService.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T071 SessionPackAccessTokenService in packages/features/session-packs/services/SessionPackAccessTokenService.ts"
Task: "T082 webhook field in packages/features/webhooks/lib/sendPayload.ts"
Task: "T083 CalendarEvent.sessionPack in packages/types/Calendar.d.ts"
Task: "T086 Booker store slice in packages/features/bookings/Booker/store.ts"
```

## Parallel Example: User Story 3

```bash
Task: "T107 reject return in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts"
Task: "T108 request-reschedule return in packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts"
Task: "T109 credential-removal return in packages/features/credentials/handleDeleteCredential.ts"
Task: "T110 app-store returner calls in packages/app-store/vital/lib/reschedule.ts and wipemycalother/lib/reschedule.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational (schema sign-off, plan G15)
2. Phase 3 US1: hosts can sell packs and record purchases (replaces spreadsheet + payment link)
3. **Stop and validate** with quickstart scenarios 1–6; keep the flag off in production

### Usable beta (all P1)

4. US2 (book with pack) → US3 (returns and carry-over). Do not enable the flag for design partners before US3 is in: without it, cancellations would lose sessions
5. Validate quickstart scenarios 7–13, the concurrency smoke test and the security checks

### Incremental delivery

6. US4 (practice-wide packs) and US5 (sharing and manage page), in parallel
7. US6 (recurring and seats), then US7 (holders tooling, needed for GA)
8. Polish: reminders, E2E, full checks

### PR slicing

Follow plan.md → "Delivery slices": Phase 1–2 = slices 1–2; US1 = slices 2–5; US2 = slices 6–7; US3 = slice 8; US6 = slices 8–9; US5 + US7 = slice 10; Polish = slice 11. Split any phase that exceeds 500 lines or 10 code files.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Prisma only in `packages/features/session-packs/repositories/*Repository.ts`; `select`, never `include`; no `as any`
- `ErrorWithCode` in services, `TRPCError` only in routers
- Commit after each task or logical group, using conventional commits

## Implementation Decisions

Decisions taken during `/speckit-implement` where the documents left a choice open (no reviewer was available):

- **Manage code issued on activation**: only the sha256 hash is stored, so a fresh code is generated when a purchase becomes ACTIVE (`activateIfPending` writes the new hash) and sent in the "Pack purchased" email. Booking confirmation emails therefore show "Paid with pack · N left" without a manage link.
- **Manual holders**: `addManualHolder` records `amount = 0`, `source = MANUAL`; `PAYMENT_MISMATCH` is audited once per purchase.
- **tRPC error conversion**: the shared `errorConversionMiddleware` does not see errors under tRPC v11 (`next()` returns `{ ok: false }`), so session-pack procedures use local `sessionPacksAuthedProcedure` / `sessionPacksPublicProcedure` that convert `ErrorWithCode` from the result. Fixing the shared middleware is left to its own PR.
- **Rate limits**: `salesPage`, `purchaseStatus`, `listForBooker` use the "common" limit because the return page polls them; all other public procedures use "core". The checkout cancel route is rate limited like the return route.
- **Cron with flag off** returns `{ ok: true, sent: 0 }` instead of 404 so the daily workflow's `curl -f` does not fail.
- **PayPal webhooks** now also subscribe to `PAYMENT.CAPTURE.REFUNDED` / `REVERSED`; existing installs need their webhook re-registered to receive refund flags.
- **Pack bookings are confirmed like free bookings** (price treated as 0 for the confirmation decision), unless the event type requires confirmation.
- **Seat moved to an empty slot**: the seat's attendee row is deleted before the new booking exists, so its USED redemption is carried over at booking creation by matching original booking + no attendee + booker email (`carryOverDetachedSeat`).
- **Route collision**: `/<user>/packs` and `/<user>/packs/embed` are explicit pages rendering the profile `[type]` page; a pack slug `embed` is therefore not reachable.
- **Navigation**: the nav item is gated by the `session-packs` flag only; the "installed payment app" requirement is enforced in the pack form (warning + disabled save) instead of the shell.
- **T165**: manual scenarios were covered by the automated equivalents (service, handler, booking-scenario and DB-backed integration tests against a local Postgres with all migrations applied); a browser walkthrough was not possible in this environment.
- **Known follow-ups**: BOOKING_REQUESTED webhooks (built later by `BookingPayloadBuilder`) do not yet carry `sessionPackPurchaseUid`; the pack panel is hidden on reschedule links, so after a host's "request reschedule" the booker cannot pick a pack again on that link.
