---

description: "Task list for Session Packs — sell sessions in bundles"
---

# Tasks: Session Packs — sell sessions in bundles

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md ("Test plan — what must exist before the flag is turned on", gate G7 ≥ 80% coverage of new code) makes them a condition of delivery. Unit tests are co-located (`*.test.ts`), database-backed invariants use `*.integration-test.ts`, booking flows use `packages/testing/src/lib/bookingScenario`. Write each story's tests with (or before) its implementation; Playwright runs on request only.

**Organization**: Tasks are grouped by user story. Each story phase maps to one or more delivery slices in plan.md ("Delivery slices"); every slice is a draft PR under 500 lines / 10 code files, merged in order, dark behind the `session-packs` flag.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Field rules are cited as `Entity.field` and are defined in [data-model.md](./data-model.md); the cited definition is canonical and is not restated here
- `R#` = decision in [research.md](./research.md); `FR-###` = requirement in [spec.md](./spec.md)

## Path Conventions

Yarn/Turbo monorepo, paths from the repository root (plan.md "Project Structure"):

- Domain code: `packages/features/session-packs/{repositories,services,di,lib}` — never imports `@calcom/trpc`
- Pure helpers and DTOs: `packages/lib/sessionPacks/`, `packages/lib/dto/` — never import features, app-store or tRPC
- tRPC: `packages/trpc/server/routers/viewer/sessionPacks/` (authed) and `.../sessionPacksPublic/` (public), `X.handler.ts` + `X.schema.ts`, no Prisma in handlers
- Web: `apps/web/modules/session-packs/{views,components,hooks}`, App Router pages under `apps/web/app/`
- Payment apps: `packages/app-store/<app>/lib/PaymentService.ts` — never import `packages/features`

## Rules every task must follow

- Authorisation is decided in a service from server-derived identity (session, verified token, signed cookie). Client-supplied ids (`packId`, `purchaseId`, `memberId`, `coverageId`, `purchaseUid`, `eventTypeId`) are always resolved together with the actor's scope (plan.md "Who may do what"); a miss is the uniform not-found.
- Each audience receives only its DTO from data-model.md "DTOs"; link tokens and secrets are never returned by any procedure.
- "Paid with pack" is the existence of an `IN_USE` `SessionPackUsage`; never `Booking.paid`, never `Booking.metadata`, never a request field (R4).
- Every procedure, page, cron step and the booking integration goes through `assertSessionPacksEnabled()`.
- Prisma only in `Prisma*Repository` classes, `select` not `include`; services through DI modules/containers; `ErrorWithCode` outside tRPC routers; UI strings in `packages/i18n/locales/en/common.json`; permission checks in `page.tsx`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Registration points the slice hangs on (start of delivery slice 1)

- [X] T001 Create `packages/features/session-packs/di/tokens.ts` exporting `SESSION_PACKS_DI_TOKENS` (a token + module token per repository and service named in plan.md "Project Structure") and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T002 [P] Add the `"session-packs"` flag key to `AppFlags` in `packages/features/flags/config.ts` and to the initial flag data in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T003 [P] Add `SessionPackNotUsable`, `SessionPackNotFound` and the form-validation codes to `ErrorCode` in `packages/lib/errorCodes.ts` (data-model.md "Changes to existing models and types")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag seed, shared helpers and DTOs (delivery slice 1 — schema-only PR for review, see R19 and plan.md gate G10)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add models `SessionPack` and `SessionPackCoverage` with enum `SessionPackCoverageStatus` and back-relations on `User` and `EventType` to `packages/prisma/schema.prisma`, with types, relations, uniques and indexes per data-model.md: `SessionPack.ownerId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentAppId`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.archivedAt`, `SessionPackCoverage.packId`, `SessionPackCoverage.eventTypeId`, `SessionPackCoverage.status`, `SessionPackCoverage.decidedByUserId`, `SessionPackCoverage.decidedAt`
- [X] T005 Add models `SessionPackPurchase` and `SessionPackMember` with enums `SessionPackPurchaseStatus` and `SessionPackPurchaseSource` to `packages/prisma/schema.prisma` per data-model.md: `SessionPackPurchase.uid`, `SessionPackPurchase.packId`, `SessionPackPurchase.buyerName`, `SessionPackPurchase.buyerEmail`, `SessionPackPurchase.status`, `SessionPackPurchase.source`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.priceAmount`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.checkoutExpiresAt`, `SessionPackPurchase.paymentAppId`, `SessionPackPurchase.paymentExternalId`, `SessionPackPurchase.paidAt`, `SessionPackPurchase.activatedAt`, `SessionPackPurchase.createdByUserId`, `SessionPackPurchase.closedAt`, `SessionPackPurchase.closedByUserId`, `SessionPackPurchase.manageSecret`, `SessionPackPurchase.manageTokenHash`, `SessionPackPurchase.manageLinkVersion`, `SessionPackPurchase.expiringNoticeSentAt`, `SessionPackMember.purchaseId`, `SessionPackMember.name`, `SessionPackMember.email`, `SessionPackMember.viewSecret`, `SessionPackMember.viewTokenHash`
- [X] T006 Add models `SessionPackUsage`, `SessionPackLedgerEntry` and `SessionPackEmailChallenge` with enums `SessionPackUsageStatus`, `SessionPackLedgerAction`, the usage role / return-reason enums and the ledger actor-type enum, plus the `Booking` back-relation, to `packages/prisma/schema.prisma` per data-model.md: `SessionPackUsage.purchaseId`, `SessionPackUsage.bookingId`, `SessionPackUsage.seatReferenceUid`, `SessionPackUsage.eventTypeId`, `SessionPackUsage.bookedByEmail`, `SessionPackUsage.bookedByRole`, `SessionPackUsage.status`, `SessionPackUsage.originalBookingUid`, `SessionPackUsage.carriedOverCount`, `SessionPackUsage.returnedAt`, `SessionPackUsage.returnReason`, `SessionPackLedgerEntry.id`, `SessionPackLedgerEntry.packId`, `SessionPackLedgerEntry.purchaseId`, `SessionPackLedgerEntry.action`, `SessionPackLedgerEntry.actorType`, `SessionPackLedgerEntry.actorUserId`, `SessionPackLedgerEntry.actorEmail`, `SessionPackLedgerEntry.usageId`, `SessionPackLedgerEntry.bookingUid`, `SessionPackLedgerEntry.eventTypeId`, `SessionPackLedgerEntry.sessionsTotalBefore`, `SessionPackLedgerEntry.sessionsTotalAfter`, `SessionPackLedgerEntry.sessionsUsedBefore`, `SessionPackLedgerEntry.sessionsUsedAfter`, `SessionPackLedgerEntry.note`, `SessionPackEmailChallenge.id`, `SessionPackEmailChallenge.emailHash`, `SessionPackEmailChallenge.codeHash`, `SessionPackEmailChallenge.requesterHash`, `SessionPackEmailChallenge.attempts`, `SessionPackEmailChallenge.expiresAt`, `SessionPackEmailChallenge.consumedAt`
- [X] T007 Create `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql` (`yarn prisma migrate dev --create-only`) and add by hand the raw SQL Prisma cannot express: the three CHECK constraints on `SessionPackPurchase.sessionsUsed` / `SessionPackPurchase.sessionsTotal` and the two partial unique indexes on `SessionPackUsage.bookingId` / `SessionPackUsage.seatReferenceUid` (data-model.md, entity sections "SessionPackPurchase" and "SessionPackUsage"); confirm no existing column changes; run `yarn prisma generate`
- [X] T008 [P] Create `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql` inserting the `session-packs` row into `Feature` (disabled, `OPERATIONAL`, `ON CONFLICT DO NOTHING`) following `agents/rules/data-prisma-feature-flags.md`
- [X] T009 [P] Implement `normalizeEmail` in `packages/lib/sessionPacks/normalizeEmail.ts` with `normalizeEmail.test.ts` (rule in data-model.md intro and R19: trim + lower-case only, no dot/plus-tag handling)
- [X] T010 [P] Implement HMAC sign/verify helpers in `packages/lib/sessionPacks/signedToken.ts` with `signedToken.test.ts`: key derived from `CALENDSO_ENCRYPTION_KEY` with a per-purpose label, `v1.<payload>.<sig>` format, `timingSafeEqual`, embedded expiry, **fail closed when the key is missing** and no default secret (R7, R9); tests cover tampered payload, tampered signature, expired token, wrong label, missing key
- [X] T011 [P] Implement the zod pack schema shared by form and procedures in `packages/lib/sessionPacks/validation.ts` with `validation.test.ts`, applying the rules of `SessionPack.title`, `SessionPack.slug`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.validityDays` and `SessionPack.maxPurchasesPerEmail` from data-model.md, and requiring at least one event type id (FR-002); tests cover each boundary in spec US1 scenario 2
- [X] T012 [P] Create the audience-specific DTOs of data-model.md "DTOs" as `packages/lib/dto/SessionPackDto.ts`, `SessionPackPublicDto.ts`, `SessionPackPurchaseForOwnerDto.ts`, `SessionPackPurchaseForHolderDto.ts`, `SessionPackPurchaseForMemberDto.ts`, `SessionPackBookerPanelItemDto.ts`, `SessionPackCoverageForHostDto.ts`, each with a zod schema, string-literal unions instead of Prisma enums, and none of the fields its "Never contains" column lists
- [X] T013 [P] Implement `assertSessionPacksEnabled()` in `packages/features/session-packs/lib/assertSessionPacksEnabled.ts` (global `session-packs` flag through the existing features repository; throws `ErrorCode.SessionPackNotFound`) with `assertSessionPacksEnabled.test.ts` (R16)
- [X] T014 Implement `PrismaSessionPackLedgerRepository` (append-only `create` accepting an optional `tx`, `findByPurchaseId`) in `packages/features/session-packs/repositories/PrismaSessionPackLedgerRepository.ts` with `packages/features/session-packs/di/SessionPackLedgerRepository.module.ts`; `SessionPackLedgerEntry.note` and the before/after balance columns per data-model.md (FR-059)

**Checkpoint**: `yarn prisma generate` and `yarn type-check:ci --force` pass; migrations apply on a clean database; user story work can begin

---

## Phase 3: User Story 1 - Host creates a pack and a client buys it (Priority: P1) 🎯 MVP

**Goal**: A host defines a pack in **Packs**, it gets a public sales page and profile tab, a client pays through the host's payment app, the purchase is activated only on provider confirmation and the buyer gets "Pack purchased" with a Manage link. (Delivery slices 2–5.)

**Independent Test**: quickstart.md scenario 1 — create a pack covering an own event type, buy it with the mock payment app, see the purchase active with the right sessions and expiry (database / `list` purchase counts) and the email in the mail catcher; an abandoned checkout stays unpaid on the return screen.

### Tests for User Story 1

- [X] T015 [P] [US1] Unit tests in `packages/features/session-packs/services/SessionPackService.test.ts`: FR-001–FR-005 and FR-009; non-owner gets not-found; own event type → `APPROVED`, another user's → `PENDING`, hidden / team / non-existent event type id refused; slug clash; delete refused once a purchase was activated or a checkout is open; payment app without a credential or without pack-checkout support refused
- [X] T016 [P] [US1] Unit tests in `packages/features/session-packs/services/PackCheckoutService.test.ts` and `PackPurchaseActivationService.test.ts`: per-email limit counts only ever-activated purchases (FR-016); price/sessions/validity snapshot (FR-013); activation only on `paid` + equal amount + same currency + before `checkoutExpiresAt`; mismatch, replay and late payment do not activate and write the ledger entry; email queued once (SC-009)
- [X] T017 [P] [US1] Integration test `packages/features/session-packs/services/PackPurchaseActivationService.integration-test.ts`: N concurrent `reconcile` calls for one paid purchase → exactly one `ACTIVATED` ledger entry and one queued email; lapsed purchase never activates
- [X] T018 [P] [US1] Unit tests in `packages/features/session-packs/services/PackLinkTokenService.test.ts`: token is deterministic for a secret, not derivable from `uid` or ids, lookup is by hash only, fails closed without the server key
- [X] T019 [P] [US1] Handler tests in `packages/trpc/server/routers/viewer/sessionPacks/sessionPacks.handlers.test.ts` and `packages/trpc/server/routers/viewer/sessionPacksPublic/checkout.handlers.test.ts`: flag off → `NOT_FOUND`; another user's `packId` → `NOT_FOUND`; `checkoutStatus` returns status only and a uniform `NOT_FOUND` for unknown uids

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement `PrismaSessionPackRepository` (packs and coverage rows; every read/write by id also filters `ownerId`; public lookup by username + slug; purchasable predicate inputs; search of eligible event types by id set) in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` with `packages/features/session-packs/di/SessionPackRepository.module.ts`; uniqueness per `SessionPack.slug` and transitions per `SessionPackCoverage.status` in data-model.md
- [X] T021 [P] [US1] Implement `PrismaSessionPackPurchaseRepository` (create awaiting-payment row, conditional activation update, count ever-activated per pack + email, find by `uid`, find by `manageTokenHash`, list by pack) in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts` with `packages/features/session-packs/di/SessionPackPurchaseRepository.module.ts`; activation is the single conditional update described under data-model.md "SessionPackPurchase" (`SessionPackPurchase.status`, `SessionPackPurchase.checkoutExpiresAt`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.paymentExternalId`)
- [X] T022 [US1] Implement `SessionPackService` (list, get, create, update, duplicate, archive, unarchive, delete, installed payment apps with `supportsPackCheckout`) in `packages/features/session-packs/services/SessionPackService.ts` with `di/SessionPackService.module.ts` and `di/SessionPackService.container.ts`: validate with the schema from T011, re-check every event type per `SessionPackCoverage.eventTypeId` and the payment app per `SessionPack.paymentAppId` and `SessionPack.currency` (data-model.md), set coverage `APPROVED` only when the event type's owner is the pack owner and `PENDING` otherwise (FR-007, R10), write coverage ledger entries
- [X] T023 [P] [US1] Add `PackCheckoutState`, `PackCheckoutInput` and the three optional methods to `IAbstractPaymentService` in `packages/types/PaymentService.d.ts` exactly as in contracts/payment-app-pack-checkout.md
- [X] T024 [P] [US1] Implement `createPackCheckout`, `getPackCheckoutStatus`, `cancelPackCheckout` in `packages/app-store/stripepayment/lib/PaymentService.ts` (Checkout Session `mode: "payment"` on the connected account, no fee or split, expiry ≤ `expiresAt`; status from the provider's `payment_status`, `amount_total`, `currency`) meeting the five implementation obligations of contracts/payment-app-pack-checkout.md
- [X] T025 [P] [US1] Implement the same three methods as a test double in `packages/app-store/mock-payment-app/lib/PaymentService.ts`, active only with `MOCK_PAYMENT_APP_ENABLED`, able to report each `PackCheckoutState` and a mismatched amount/currency
- [X] T026 [P] [US1] Implement `PackLinkTokenService` (generate `SessionPackPurchase.manageSecret`, derive the Manage token and `SessionPackPurchase.manageTokenHash`, rebuild the link for emails, resolve a token to a purchase) in `packages/features/session-packs/services/PackLinkTokenService.ts` with `di/PackLinkTokenService.module.ts`, construction per R9 and data-model.md
- [X] T027 [US1] Implement `PackCheckoutService.start` in `packages/features/session-packs/services/PackCheckoutService.ts` with `di/PackCheckoutService.module.ts` and `.container.ts`: pack must be purchasable (data-model.md "SessionPack — Derived"), enforce `SessionPack.maxPurchasesPerEmail` before any provider call (FR-016), create the purchase with the snapshot fields `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.priceAmount`, `SessionPackPurchase.currency`, `SessionPackPurchase.validityDays`, `SessionPackPurchase.checkoutExpiresAt` (data-model.md), resolve the payment service from the **pack owner's** credential, call `createPackCheckout`, store `SessionPackPurchase.paymentExternalId`, write `CHECKOUT_STARTED`, schedule the reconcile re-checks listed in contracts/pages-emails-jobs.md "Jobs"
- [X] T028 [US1] Implement `PackPurchaseActivationService.reconcile(purchaseId)` in `packages/features/session-packs/services/PackPurchaseActivationService.ts` with `di/PackPurchaseActivationService.module.ts` and `.container.ts`, meeting "Obligations of the caller" in contracts/payment-app-pack-checkout.md: nothing from the browser reaches the decision; only the call whose conditional update changes the row writes `ACTIVATED` and queues the email; mismatch → ledger entry, late payment → `PAID_AFTER_LAPSE`, over-limit at activation → still activated and `LIMIT_EXCEEDED_AT_ACTIVATION` (R2, R19)
- [X] T029 [P] [US1] Add the "Pack purchased" email: `packages/emails/session-pack-email-service.ts`, `packages/emails/templates/session-pack-purchased-email.ts`, `packages/emails/src/templates/SessionPackPurchasedEmail.tsx` (export from `packages/emails/src/templates/index.ts`), with `packages/emails/templates/session-pack-purchased-email.test.ts`: sent to `SessionPackPurchase.buyerEmail` only, contains pack, sessions, expiry and the Manage link, user-entered text rendered as text (FR-053, FR-056)
- [X] T030 [US1] Add tasker task types `sessionPackReconcileCheckout` and `sessionPackSendPurchasedEmail` to `TaskPayloads` in `packages/features/tasker/tasker.ts`, register them in `packages/features/tasker/tasks/index.ts`, and implement `packages/features/tasker/tasks/sessionPackReconcileCheckout.ts` and `packages/features/tasker/tasks/sessionPackSendPurchasedEmail.ts` (lazy-import the containers; `referenceUid` = purchase id so repeats collapse; SC-012)
- [X] T031 [US1] Create the authed router `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` with `list`, `get`, `paymentApps`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete` (`*.handler.ts` + `*.schema.ts` each) per contracts/trpc-session-packs.md, the endpoint file `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`, and the `sessionPacks` entry in `ENDPOINTS` in `packages/trpc/react/shared.ts`; handlers only call the container and `assertSessionPacksEnabled`
- [X] T032 [US1] Create the public router `packages/trpc/server/routers/viewer/sessionPacksPublic/_router.tsx` with `startCheckout` and `checkoutStatus` per contracts/trpc-session-packs.md, the endpoint file `apps/web/pages/api/trpc/sessionPacksPublic/[trpc].ts` and the `ENDPOINTS` entry in `packages/trpc/react/shared.ts`; include a shared `rateLimitPackRequest` helper in `packages/trpc/server/routers/viewer/sessionPacksPublic/util.ts` applying `checkRateLimitAndThrowError` on hashed requester IP and hashed target (R17, FR-023)
- [X] T033 [P] [US1] Add tRPC hooks `apps/web/modules/session-packs/hooks/useSessionPacks.ts` and `apps/web/modules/session-packs/hooks/usePackCheckout.ts`
- [X] T034 [US1] Build the pack form and list: `apps/web/modules/session-packs/components/SessionPackForm.tsx` (uses the T011 schema; Valid for picker listing the host's own event types; payment apps without pack checkout shown as unavailable with the reason) and `apps/web/modules/session-packs/views/session-packs-listing-view.tsx`, `session-pack-edit-view.tsx` (archive offered when delete is refused)
- [X] T035 [US1] Add pages `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`, `packs/new/page.tsx`, `packs/[id]/page.tsx`: `notFound()` when the flag is off, owner check in `page.tsx` (not-found for non-owners)
- [X] T036 [P] [US1] Add the `session-packs` navigation item in `apps/web/modules/shell/navigation/Navigation.tsx`, hidden when the flag is off (via `useShouldDisplayNavigationItem`) or the user has no installed payment app (FR-058)
- [X] T037 [US1] Add the public sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` with `apps/web/modules/session-packs/views/session-pack-sales-view.tsx` (server-loaded `SessionPackPublicDto`; name + email form → `startCheckout` → redirect; "payment unavailable" when the owner no longer has the credential; not-found when archived or not purchasable; description through the event-type description sanitiser, everything else as text)
- [X] T038 [US1] Add the return screen `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/purchased/page.tsx` with `apps/web/modules/session-packs/views/session-pack-purchased-view.tsx`: calls `checkoutStatus` and shows status only — never pack contents, buyer data or links (FR-014, spec US1 scenario 4)
- [X] T039 [US1] Add the Packs tab to `apps/web/modules/users/views/users-public-view.tsx` and its data to `apps/web/server/lib/[user]/getServerSideProps.ts` (purchasable packs only; tab hidden when none; skip the single-event-type redirect when packs exist or `tab=packs`), and add `apps/web/app/(booking-page-wrapper)/[user]/packs/page.tsx` rendering the user's event type with slug `packs` if one exists, else redirecting to `?tab=packs` (R15)
- [X] T040 [US1] Add all US1 strings to `packages/i18n/locales/en/common.json` (Packs area, form field messages, sales page, return screen, "Pack purchased" email)

**Checkpoint**: quickstart.md scenario 1 passes with the mock payment app; nothing can yet be booked with a pack

---

## Phase 4: User Story 2 - Client books with their pack (Priority: P1)

**Goal**: A holder who has shown the email is theirs sees **Your sessions** in the Booker, books without paying, and exactly one session is taken in the same transaction as the booking. (Delivery slices 6–8.)

**Independent Test**: quickstart.md scenario 2 — with an active purchase, no pack is shown for a merely typed email; after the one-time code the panel appears, the booking is created with no payment, the balance drops by one, and each listed refusal answers "This pack can't be used for this booking." with the balance unchanged.

**⚠️ Release rule**: US2 and US3 (Phase 5) must both be merged before the flag is enabled anywhere (plan.md: slices 7 and 9 ship together; FR-041).

### Tests for User Story 2

- [X] T041 [P] [US2] Unit + integration tests `packages/features/session-packs/services/PackEmailProofService.test.ts` and `PackEmailProofService.integration-test.ts`: attempt cap and single use per `SessionPackEmailChallenge.attempts` / `SessionPackEmailChallenge.consumedAt`, expiry per `SessionPackEmailChallenge.expiresAt`, issuance limits (data-model.md "SessionPackEmailChallenge"), concurrent wrong guesses never exceed the cap, tampered / expired / foreign-key cookie rejected, unverified signed-in email not accepted, identical response and timing path whether or not the email has packs
- [X] T042 [P] [US2] Unit tests `packages/features/session-packs/services/PackBookerPanelService.test.ts`: no proof ⇒ empty list; items only for proven emails; member sees own upcoming sessions only; ordering (covering first, earliest expiry first, no-expiry last); non-covering flagged
- [X] T043 [P] [US2] Booking-scenario tests `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.test.ts`: accepted pack → no `Payment`, `Booking.paid` false, usage `IN_USE`, response and webhook `sessionPack` fields; every FR-027 refusal returns the same message and creates no booking; spoofed `metadata` without `sessionPack` → normal paid flow; requires-confirmation event → `PENDING` with the session held; guest email gains nothing; flag off or `creationSource` ≠ `WEBAPP` → refused
- [X] T044 [P] [US2] Integration test `packages/features/session-packs/services/SessionPackBookingService.integration-test.ts`: two concurrent bookings for the last session → exactly one booking and one usage; booking insert conflict after the increment → balance unchanged; invariant `sessionsUsed = count(IN_USE)` asserted after every case (SC-004)

### Implementation for User Story 2

- [X] T045 [P] [US2] Implement `PrismaSessionPackEmailChallengeRepository` (create, count recent by `SessionPackEmailChallenge.emailHash` / `SessionPackEmailChallenge.requesterHash`, atomic increment-then-read of `SessionPackEmailChallenge.attempts`, conditional consume, delete expired) in `packages/features/session-packs/repositories/PrismaSessionPackEmailChallengeRepository.ts` with `di/SessionPackEmailChallengeRepository.module.ts`; `SessionPackEmailChallenge.codeHash` per data-model.md — no plain email or code stored
- [X] T046 [P] [US2] Implement `PrismaSessionPackUsageRepository` use-path methods accepting `tx` (conditional increment of `SessionPackPurchase.sessionsUsed` requiring exactly one changed row, insert usage, find `IN_USE` by booking id, list upcoming by purchase and by `SessionPackUsage.bookedByEmail`) in `packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts` with `di/SessionPackUsageRepository.module.ts`; fields `SessionPackUsage.bookingId`, `SessionPackUsage.bookedByRole`, `SessionPackUsage.status`, `SessionPackUsage.originalBookingUid` per data-model.md; predicate per R3
- [X] T047 [US2] Implement `PackEmailProofService` in `packages/features/session-packs/services/PackEmailProofService.ts` with `di/PackEmailProofService.module.ts` and `.container.ts`: `requestCode` (always issues and sends, same result for every email, DB-enforced issuance limits), `verifyCode` (attempt counted before comparison, constant-time compare, single use), `issueDeviceProof` / `resolveProof({ cookies, session, header })` returning proven emails from the `cal_pack_proof` cookie (attributes and 5-email cap per R7), a signed-in user's **verified** email, and the 30-minute `x-cal-pack-proof` token; built on `signedToken.ts` (T010); send the code with the existing `packages/emails/templates/attendee-verify-email.ts` template
- [X] T048 [US2] Add `requestEmailCode`, `verifyEmailCode` and `bookerPanel` (`*.handler.ts` + `*.schema.ts`) to `packages/trpc/server/routers/viewer/sessionPacksPublic/_router.tsx` per contracts/trpc-session-packs.md: `bookerPanel` takes **no email input**; cookie set through `ctx.res` as `reserveSlot.handler.ts` does; rate limited on requester and target
- [X] T049 [US2] Implement `PackBookerPanelService` in `packages/features/session-packs/services/PackBookerPanelService.ts` with `di/PackBookerPanelService.module.ts` and `.container.ts`, returning `SessionPackBookerPanelItemDto[]` for proven emails only (usable purchases where the email is buyer or current member; `coversEventType` from `APPROVED` coverage; upcoming sessions per role, FR-024) using Map/Set lookups
- [X] T050 [US2] Implement `PackBookingEligibilityService` in `packages/features/session-packs/services/PackBookingEligibilityService.ts` with `di/PackBookingEligibilityService.module.ts`: acceptance rule checks 1–5 of contracts/booking-with-pack.md, every failure throwing the same `ErrorWithCode(ErrorCode.SessionPackNotUsable)` with the fixed message (R3, spec A11); unit tests in `PackBookingEligibilityService.test.ts`, one per refusal
- [X] T051 [US2] Implement `SessionPackBookingService` (`resolveForNewBooking`, `consumeInTransaction(tx, booking)`, `afterCommit`) in `packages/features/session-packs/services/SessionPackBookingService.ts` with `di/SessionPackBookingService.module.ts`: consume = conditional increment + usage + `SESSION_USED` ledger entry in the caller's transaction, throwing the uniform error when no row changes; `afterCommit` never throws (FR-029, FR-030)
- [X] T052 [P] [US2] Add optional `sessionPack: { purchaseUid }` to `packages/features/bookings/lib/bookingCreateBodySchema.ts` and `sessionPackProof` to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts` (contracts/booking-with-pack.md "Request addition")
- [X] T053 [P] [US2] Add `sessionPack?: { title: string }` to `CalendarEvent` in `packages/types/Calendar.d.ts` and system-set `sessionPack?: { purchaseUid: string; title: string }` to `EventPayloadType` in `packages/features/webhooks/lib/sendPayload.ts` (FR-060; nothing read from or written to `metadata`)
- [X] T054 [US2] Add the optional `withinTransaction(tx, booking)` callback to `saveBooking` / `createBooking` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, invoked inside the existing `$transaction` after the insert so a throw rolls the booking back (R3); no behaviour change when absent
- [X] T055 [US2] Integrate into `packages/features/bookings/lib/service/RegularBookingService.ts` following plan.md "Booking handler order" steps 1 and 3–7 (new booking path): refuse a pack reference when the flag is off, `creationSource` is not `WEBAPP` or the proof is absent (FR-036); effective price 0 only after eligibility passes; pass `consumeInTransaction`; set `evt.sessionPack`, the webhook field and the response `sessionPack: { title, sessionsLeft }` from the usage; add the dependency in `packages/features/bookings/di/RegularBookingService.module.ts`
- [X] T056 [US2] Wire the new constructor dependency for API v2 only so it compiles: export what is needed from `packages/platform/libraries/bookings.ts` and update `apps/api/v2/src/lib/services/regular-booking.service.ts`, `apps/api/v2/src/lib/modules/regular-booking.module.ts` (and its tokens file); no API behaviour or DTO change
- [X] T057 [US2] Build `bookingMeta.sessionPackProof` in `apps/web/pages/api/book/event.ts` from the request's cookies, session and `x-cal-pack-proof` header via `PackEmailProofService.resolveProof`; nothing from the body
- [X] T058 [P] [US2] Add `hasSessionPacks: boolean` to the public event data in `packages/features/eventtypes/lib/getPublicEvent.ts` (definition in R8; independent of any email; `false` when the flag is off)
- [X] T059 [P] [US2] Add `selectedSessionPackPurchaseUid` and memory-only `sessionPackProofToken` to `packages/features/bookings/Booker/store.ts`, and add `sessionPack.purchaseUid` to the request in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx` when a pack is selected
- [X] T060 [US2] Add the optional `sessionPacks` prop (shape in contracts/pages-emails-jobs.md "Booker") to `apps/web/modules/bookings/components/Booker.tsx` and create `apps/web/modules/session-packs/components/BookerSessionPacksPanel.tsx` and `ConfirmPackEmailDialog.tsx` implementing the behaviour table there: generic "Have a pack? Confirm your email" link identical for every email, panel only when an item's proven email equals the typed email, pre-selection, untick, non-covering items disabled
- [X] T061 [US2] Create `apps/web/modules/session-packs/hooks/useBookerSessionPacks.ts` and pass its result from `apps/web/modules/bookings/components/BookerWebWrapper.tsx` (send the in-memory proof token as `x-cal-pack-proof` on the panel query and the booking request); the Platform wrapper passes nothing
- [X] T062 [US2] Hide the price badge and payment step and label the button "Book with pack" while a pack is selected, in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `apps/web/modules/bookings/components/EventMeta.tsx` (FR-026; same in the embed)
- [X] T063 [US2] Show "Paid with {title}" and, only when the viewer's proof covers the usage's `bookedByEmail`, "· {n} left" on the success page: `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx` (FR-035, R19)
- [X] T064 [US2] Add `sessionPack: { title }` for bookings with an `IN_USE` usage to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` (through a repository method, batched) and render the "Paid with pack" badge in `apps/web/components/booking/BookingListItem.tsx`; no balance (FR-052)
- [X] T065 [US2] Add all US2 strings to `packages/i18n/locales/en/common.json` (panel, confirm-email dialog, button, uniform refusal message, success line, badge)

**Checkpoint**: quickstart.md scenario 2 passes; do not enable the flag until Phase 5 is merged

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

**Goal**: Rescheduling keeps the same session; every way a booking stops happening before its start returns exactly one session, once. (Delivery slice 9.)

**Independent Test**: quickstart.md scenario 3 — book, reschedule three times, cancel: balance −1, unchanged ×3, back to the original; a repeated cancel returns nothing; request-reschedule returns and rebooking uses one again; decline returns.

### Tests for User Story 3

- [X] T066 [P] [US3] Unit tests `packages/features/session-packs/services/PackSessionReturnService.test.ts`: idempotent return, no return at or after start (FR-039), return to an expired or closed purchase leaves it unusable (FR-042), sweep returns only missed usages and never double-returns
- [X] T067 [P] [US3] Booking-scenario tests `packages/features/bookings/lib/handleNewBooking/test/session-pack-reschedule.test.ts` and `packages/features/bookings/lib/handleCancelBooking/test/session-pack-return.test.ts`: client and host reschedule ×N keep one usage (re-pointed, `carriedOverCount` grows, no `sessionPack` needed in the request, expiry/closure/coverage not re-checked); cancel, repeated cancel, cancel after start; request-reschedule then rebook with and without the pack; decline single and series; recurring "cancel remaining"
- [X] T068 [P] [US3] Integration test `packages/features/session-packs/services/PackSessionReturnService.integration-test.ts`: random sequences of reschedule / cancel / decline / sweep leave `sessionsUsed = count(IN_USE)` and balance = total − standing bookings (SC-005); concurrent double cancel returns once
- [X] T069 [P] [US3] Add a test case to the existing tests for `packages/features/credentials/handleDeleteCredential.ts` proving a pack booking (no `Payment` row) is untouched when the payment credential is removed (plan.md "Session return call sites")

### Implementation for User Story 3

- [X] T070 [US3] Add carry-over and return methods to `packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts`: conditional re-point by `tx` (`SessionPackUsage.bookingId`, `SessionPackUsage.carriedOverCount`), conditional `IN_USE → RETURNED` with guarded decrement (`SessionPackUsage.status`, `SessionPackUsage.returnedAt`, `SessionPackUsage.returnReason` per data-model.md), and the batched sweep query of R6
- [X] T071 [US3] Implement `PackSessionReturnService` (`returnForBooking({ bookingId | seatReferenceUid, reason, actor })`, `sweep()`) in `packages/features/session-packs/services/PackSessionReturnService.ts` with `di/PackSessionReturnService.module.ts` and `.container.ts`, per R6 and the rules under "Session return" in contracts/booking-with-pack.md; writes `SESSION_RETURNED` only when a row changed
- [X] T072 [US3] Add `resolveCarryOver` and the carry-over branch of `consumeInTransaction` (re-point + `CARRIED_OVER` ledger entry, one row must change) to `packages/features/session-packs/services/SessionPackBookingService.ts` (R5)
- [X] T073 [US3] Apply plan.md "Booking handler order" step 2 in `packages/features/bookings/lib/service/RegularBookingService.ts`: when the original booking has an `IN_USE` usage the replacement is pack-paid regardless of the request, re-pointed in the same transaction that cancels the original in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; an original whose usage is `RETURNED` or absent is treated as a new booking (contracts/booking-with-pack.md "Reschedule")
- [X] T074 [US3] Call `returnForBooking` from `packages/features/bookings/lib/handleCancelBooking.ts` after the status update in both the single-booking branch and the recurring branch (per affected future booking id), inside try/catch that logs and never fails the cancellation
- [X] T075 [P] [US3] Call `returnForBooking` (reason `DECLINED`) for each rejected booking in the single and series reject branches of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`
- [X] T076 [P] [US3] Call `returnForBooking` (reason `RESCHEDULE_REQUESTED`) in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T077 [US3] Implement `PackMaintenanceService` (`lapseUnpaidCheckouts` — conditional update to `LAPSED` per `SessionPackPurchase.checkoutExpiresAt` then `cancelPackCheckout`; `sweepReturns`; `deleteExpiredChallenges`) in `packages/features/session-packs/services/PackMaintenanceService.ts` with `di/PackMaintenanceService.module.ts` and `.container.ts`, and unit tests in `PackMaintenanceService.test.ts`
- [X] T078 [US3] Add the hourly cron route `apps/web/app/api/cron/sessionPacks/route.ts` (`CRON_API_KEY` check as the existing cron routes; no-op when the flag is off; each step isolated so one failure does not stop the others), its entry in `apps/web/vercel.json`, and `.github/workflows/cron-sessionPacks.yml` modelled on `cron-bookingReminder.yml`

**Checkpoint**: quickstart.md scenarios 2 and 3 pass together; the flag may now be enabled for beta instances

---

## Phase 6: User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A coordinator finds other hosts' public event types, adds them as awaiting approval, each host approves or withdraws, and the sales page groups covered event types by host. (Delivery slice 10.)

**Independent Test**: quickstart.md scenario 4 — a colleague's event type cannot be booked with the pack before approval, can after, cannot again after withdrawal; the colleague sees the booking labelled "Paid with pack" and gets not-found on the pack and its holders.

### Tests for User Story 4

- [X] T079 [P] [US4] Unit tests in `packages/features/session-packs/services/SessionPackService.coverage.test.ts`: search returns only personal, non-hidden event types of users with a username and only public profile data; only the event type's owner can approve / withdraw (pack owner cannot approve for them — SC-008); every transition in data-model.md "SessionPackCoverage — State transitions"; host listing contains no buyer, member or balance data; approval makes existing purchases usable (FR-010); withdrawal blocks new bookings only

### Implementation for User Story 4

- [X] T080 [US4] Add `searchEventTypes`, `listCoverageForHost`, `approveCoverage`, `withdrawCoverage` to `packages/features/session-packs/services/SessionPackService.ts` and the supporting queries to `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` (coverage resolved together with `eventType.userId = actor`; sets `SessionPackCoverage.status`, `SessionPackCoverage.decidedByUserId`, `SessionPackCoverage.decidedAt` per data-model.md; `COVERAGE_APPROVED` / `COVERAGE_WITHDRAWN` ledger entries; returns `SessionPackCoverageForHostDto`)
- [X] T081 [US4] Add `searchEventTypes` (2–80 chars, ≤ 20 results, rate limited per user), `coverage.listForMyEventTypes`, `coverage.approve`, `coverage.withdraw` to `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` per contracts/trpc-session-packs.md
- [X] T082 [US4] Extend the Valid for picker in `apps/web/modules/session-packs/components/SessionPackForm.tsx` with instance-wide search and an "awaiting approval" / "withdrawn" state per event type, and add `apps/web/modules/session-packs/hooks/useSessionPackCoverage.ts`
- [X] T083 [US4] Add the "Covering my event types" tab `apps/web/modules/session-packs/views/session-pack-coverage-view.tsx` to `apps/web/modules/session-packs/views/session-packs-listing-view.tsx` with approve / withdraw actions
- [X] T084 [US4] Group approved covered event types by host with name and avatar, and omit pending ones, in `apps/web/modules/session-packs/views/session-pack-sales-view.tsx` (FR-011)
- [X] T085 [US4] Add US4 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md scenario 4 passes

---

## Phase 7: User Story 5 - Pack holder checks their pack and shares it (Priority: P2)

**Goal**: The Manage link shows the purchase, lets the buyer add/remove up to 5 members, replace the link, and start a booking with the email already established; members get a view-only link. (Delivery slice 11.)

**Independent Test**: quickstart.md scenario 5 — open the Manage link, add a member, book as that member after confirming the member's email, see the session on the Manage page; sixth member refused; replaced link dead at once; random tokens always the same not-found.

### Tests for User Story 5

- [X] T086 [P] [US5] Unit tests `packages/features/session-packs/services/PackManageService.test.ts`: 5-member cap under concurrent adds, duplicate / buyer email refused (`SessionPackMember.email`), member DTO has no people, others' sessions or Manage link, member token cannot call manage mutations, `memberId` from another purchase is not-found, unknown / malformed / rotated token and non-active purchase all give the identical not-found (SC-007, FR-043)
- [X] T087 [P] [US5] Unit tests in `packages/features/session-packs/services/PackEmailProofService.linkGrant.test.ts`: grant proves only that purchase's buyer (or that member's) email, expires after 24 h, is invalid after link replacement (`SessionPackPurchase.manageLinkVersion`) and after member removal; a removed member's booking is refused while earlier bookings are unchanged (FR-047)

### Implementation for User Story 5

- [X] T088 [US5] Add member methods (add within a transaction that enforces the cap of `SessionPackMember.purchaseId`, remove scoped to the purchase, find by `SessionPackMember.viewTokenHash`) and link rotation (new `SessionPackPurchase.manageSecret` / `SessionPackPurchase.manageTokenHash`, increment `SessionPackPurchase.manageLinkVersion`) to `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts`, per data-model.md
- [X] T089 [US5] Extend `packages/features/session-packs/services/PackLinkTokenService.ts` with member view tokens (`SessionPackMember.viewSecret`, same construction as the Manage link) and `rotateManageLink`
- [X] T090 [US5] Add link grants to `packages/features/session-packs/services/PackEmailProofService.ts` (issue a 24-hour signed grant cookie carrying purchase id, role, member id and link version; `resolveProof` returns it) and accept a current grant in `packages/features/session-packs/services/PackBookingEligibilityService.ts` and `PackBookerPanelService.ts` (R7 source 3)
- [X] T091 [US5] Implement `PackManageService` (`getForHolder`, `addMember`, `removeMember`, `replaceLink`, `startBookingAsHolder`, `getForMember`, `startBookingAsMember`) in `packages/features/session-packs/services/PackManageService.ts` with `di/PackManageService.module.ts` and `.container.ts`: returns `SessionPackPurchaseForHolderDto` / `SessionPackPurchaseForMemberDto`; members are not emailed; `replaceLink` emails the new link to the buyer only using the "Pack purchased" template with a "new link" note; `MEMBER_ADDED` / `MEMBER_REMOVED` / `LINK_REPLACED` ledger entries with actor `CLIENT_LINK`; start-booking requires `APPROVED` coverage
- [X] T092 [US5] Add `manage.get`, `manage.addMember`, `manage.removeMember`, `manage.replaceLink`, `manage.startBooking`, `member.get`, `member.startBooking` to `packages/trpc/server/routers/viewer/sessionPacksPublic/_router.tsx` per contracts/trpc-session-packs.md, rate limited on requester and token hash, uniform `NOT_FOUND`
- [X] T093 [US5] Add pages `apps/web/app/(booking-page-wrapper)/packs/manage/[token]/page.tsx` and `apps/web/app/(booking-page-wrapper)/packs/member/[token]/page.tsx` (`noindex`, `Referrer-Policy: no-referrer`, not-found when the flag is off) with views `apps/web/modules/session-packs/views/session-pack-manage-view.tsx` and `session-pack-member-view.tsx` and hook `apps/web/modules/session-packs/hooks/usePackManage.ts`
- [X] T094 [US5] Pre-select the purchase named by `?sessionPack=` when it is among the panel items, in `apps/web/modules/session-packs/hooks/useBookerSessionPacks.ts` (query values only pre-fill; the grant cookie authorises)
- [X] T095 [US5] Add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md scenario 5 passes

---

## Phase 8: User Story 6 - Host administers holders (Priority: P3)

**Goal**: The pack's owner lists purchases, adds a holder manually, closes a purchase, adjusts sessions with a note and re-checks a payment. (Delivery slice 12.)

**Independent Test**: quickstart.md scenario 6 — manual holder is active at once with an email; +1 with a note changes the total; adjustment without a note or below sessions in use is refused; a closed purchase cannot book while its upcoming bookings remain.

### Tests for User Story 6

- [X] T096 [P] [US6] Unit tests `packages/features/session-packs/services/PackHolderAdminService.test.ts`: every method is not-found for non-owners including hosts of covered event types (US6 scenario 4); manual add creates `ACTIVE` / `MANUAL` and queues the email; adjust needs a note and cannot take `SessionPackPurchase.sessionsTotal` below `SessionPackPurchase.sessionsUsed` or 0 (also under a concurrent booking); close is idempotent and blocks new bookings only; owner DTO carries no tokens

### Implementation for User Story 6

- [X] T097 [US6] Add owner-scoped purchase queries (paged list with members, usages and ledger; conditional close setting `SessionPackPurchase.closedAt` / `SessionPackPurchase.closedByUserId`; conditional total adjustment; count of active purchases with sessions left per owner) to `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts`, each joined on `pack.ownerId`
- [X] T098 [US6] Implement `PackHolderAdminService` (`list`, `add`, `close`, `adjustSessions`, `replaceManageLink` via `PackLinkTokenService.rotateManageLink` from T089, `checkPayment` via `PackPurchaseActivationService.reconcile`, `deletionImpact`) in `packages/features/session-packs/services/PackHolderAdminService.ts` with `di/PackHolderAdminService.module.ts` and `.container.ts`: manual purchases set `SessionPackPurchase.source`, `SessionPackPurchase.createdByUserId`, `SessionPackPurchase.expiresAt` per data-model.md; ledger `MANUALLY_ADDED` / `ADJUSTED` (`SessionPackLedgerEntry.note` required) / `CLOSED` with actor and balance before/after (FR-018, FR-050, FR-051)
- [X] T099 [US6] Add `holders.list`, `holders.add`, `holders.close`, `holders.adjustSessions`, `holders.replaceManageLink`, `holders.checkPayment` and `deletionImpact` to `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` per contracts/trpc-session-packs.md; the new link is emailed, never returned
- [X] T100 [US6] Add the Holders tab `apps/web/modules/session-packs/views/session-pack-holders-view.tsx` (purchases incl. awaiting-payment and lapsed flagged as such, `PAID_AFTER_LAPSE` notice, add-holder dialog, close, adjust with note, check payment, replace link) to `apps/web/modules/session-packs/views/session-pack-edit-view.tsx`, with hook `apps/web/modules/session-packs/hooks/usePackHolders.ts`
- [X] T101 [P] [US6] Show the number of affected purchases and require confirmation in the delete-account dialog in `apps/web/modules/settings/my-account/profile-view.tsx` using `deletionImpact` (R18)
- [X] T102 [US6] Add US6 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md scenario 6 passes

---

## Phase 9: User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

**Goal**: Recurring requests never create more pack-paid bookings than sessions left, and each seat booked with a pack uses and returns its own holder's session. (Delivery slice 13.)

**Independent Test**: quickstart.md scenario 7 — with 2 sessions left the occurrence input stops at 2 and a replayed request for 4 is refused with the balance unchanged; two holders each take a seat, one cancels, only that purchase gets a session back.

### Tests for User Story 7

- [X] T103 [P] [US7] Tests in `packages/features/bookings/lib/service/RecurringBookingService.test.ts` and `packages/features/session-packs/services/SessionPackBookingService.recurring.integration-test.ts`: over-ask refused up front; concurrent recurring + single requests never exceed the total; one occurrence cancelled returns one session
- [X] T104 [P] [US7] Booking-scenario tests `packages/features/bookings/lib/handleSeats/test/session-pack-seats.test.ts`: one usage per seat keyed by `SessionPackUsage.seatReferenceUid` from the booker's own purchase; seat cancel returns only that seat's session; seat moved to an existing booking, to an empty slot, owner move and merge, and last attendee leaving all keep exactly one `IN_USE` usage per seat with no return

### Implementation for User Story 7

- [X] T105 [US7] Refuse the whole request up front when occurrences exceed sessions left, and pass the pack and proof to each occurrence, in `packages/features/bookings/lib/service/RecurringBookingService.ts`; build `bookingMeta.sessionPackProof` in `apps/web/pages/api/book/recurring-event.ts` as in T057 (FR-033)
- [X] T106 [US7] Cap the occurrence input at the selected purchase's sessions left in `apps/web/modules/bookings/components/event-meta/Occurences.tsx`
- [X] T107 [US7] Add seat-aware methods (use with `SessionPackUsage.seatReferenceUid`, find `IN_USE` by seat reference, re-point by seat reference with an optional new reference) to `packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts` and seat variants of `consumeInTransaction` / `resolveCarryOver` to `packages/features/session-packs/services/SessionPackBookingService.ts`
- [X] T108 [US7] Use a session for a seat joining an existing booking through a `withinTransaction` callback in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, and attach the first seat's reference to its usage where `RegularBookingService.ts` creates the first `BookingSeat` (`packages/features/bookings/lib/service/RegularBookingService.ts`; research F8)
- [X] T109 [US7] Make usages follow their seats with no return in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`, `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`, `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` and `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts` (R5 "Seated bookings")
- [X] T110 [US7] Call `returnForBooking({ seatReferenceUid, reason: SEAT_REMOVED })` in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, inside try/catch as in T074

**Checkpoint**: quickstart.md scenario 7 passes

---

## Phase 10: User Story 8 - Pack emails keep the client informed (Priority: P3)

**Goal**: Booking emails show a "Paid with pack" block with per-recipient detail; the buyer hears when one session is left and seven days before expiry. (Delivery slice 14, email part.)

**Independent Test**: quickstart.md scenario 8 — booking down to one session sends "Pack running low" once; a purchase expiring within 7 days gets "Pack expiring" once from the cron call and nothing on a second call; guest and host copies show the pack title only.

### Tests for User Story 8

- [X] T111 [P] [US8] Unit tests `packages/emails/templates/session-pack-booking-block.test.ts` and `packages/features/session-packs/services/PackBookingEmailContextService.test.ts` covering the recipient matrix in contracts/pages-emails-jobs.md "Emails": buyer copy has balance + Manage link; member copy has balance + member link and never the Manage link; host, team, guest and other-attendee copies have the title only; calendar entries and webhook payloads contain no pack link (FR-048, FR-054)
- [X] T112 [P] [US8] Unit tests in `packages/features/session-packs/services/PackMaintenanceService.notices.test.ts` and `SessionPackBookingService.runningLow.test.ts`: running-low queued only when a booking leaves exactly 1 and once per drop; expiring notice claimed once (`SessionPackPurchase.expiringNoticeSentAt`), skipped when no sessions are left or the purchase is closed

### Implementation for User Story 8

- [X] T113 [US8] Implement `PackBookingEmailContextService.getForBooking(bookingId)` in `packages/features/session-packs/services/PackBookingEmailContextService.ts` with `di/PackBookingEmailContextService.module.ts` and `.container.ts`, returning sessions left and the role-matching link for the usage's `SessionPackUsage.bookedByEmail` only (R13)
- [X] T114 [US8] Render the "Paid with pack" block in place of the price block when `calEvent.sessionPack` is set in `packages/emails/src/templates/BaseScheduledEmail.tsx`, and pass the booker-only context as a separate argument through `packages/emails/templates/attendee-scheduled-email.ts` and `packages/emails/email-manager.ts` so it is rendered only for the attendee whose email equals the usage's booker email
- [X] T115 [P] [US8] Add "Pack running low" and "Pack expiring": `packages/emails/templates/session-pack-running-low-email.ts`, `packages/emails/templates/session-pack-expiring-email.ts`, `packages/emails/src/templates/SessionPackRunningLowEmail.tsx`, `packages/emails/src/templates/SessionPackExpiringEmail.tsx`, and send functions in `packages/emails/session-pack-email-service.ts` (buyer only)
- [X] T116 [US8] Add tasker task `sessionPackSendRunningLowEmail` (`packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts`, `packages/features/tasker/tasks/sessionPackSendRunningLowEmail.ts`, `referenceUid` = usage id) and queue it from `afterCommit` in `packages/features/session-packs/services/SessionPackBookingService.ts` when the balance after the booking is exactly 1 (FR-055)
- [X] T117 [US8] Add `sendExpiringNotices` (claim-then-send per R11) to `packages/features/session-packs/services/PackMaintenanceService.ts` and call it from `apps/web/app/api/cron/sessionPacks/route.ts`
- [X] T118 [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md scenario 8 passes; all user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Remaining providers, switch-off behaviour, end-to-end proof (rest of delivery slice 14)

- [X] T119 [P] Implement the three pack-checkout methods in `packages/app-store/paypal/lib/PaymentService.ts` (capture an approved order idempotently inside `getPackCheckoutStatus`) per contracts/payment-app-pack-checkout.md
- [X] T120 [P] Implement the three pack-checkout methods in `packages/app-store/hitpay/lib/PaymentService.ts` per contracts/payment-app-pack-checkout.md
- [X] T121 [P] Implement the three pack-checkout methods in `packages/app-store/btcpayserver/lib/PaymentService.ts` per contracts/payment-app-pack-checkout.md
- [X] T122 [P] Flag-off suite `packages/features/session-packs/lib/flagOff.test.ts`: every procedure of both routers, the cron route and a booking carrying `sessionPack` refuse while the flag is off, and no pack row changes (FR-057)
- [X] T123 [P] Audience audit test `packages/lib/dto/SessionPackDto.audience.test.ts`: each DTO schema strips the fields in its "Never contains" column (data-model.md "DTOs"), and no router output contains `manageSecret`, `manageTokenHash`, `viewSecret`, `viewTokenHash` or `credential.key`
- [X] T124 Add Playwright fixtures `apps/web/playwright/fixtures/sessionPacks.ts` and suite `apps/web/playwright/session-packs.e2e.ts` (US1, US2, US3, US5 happy paths with `mock-payment-app`) and `apps/web/playwright/session-packs-embed.e2e.ts` (panel in the embed); run only on request (`ready-for-e2e`)
- [ ] T125 (partly done — see decision I9) Run quickstart.md end to end including scenario 9 (switch off / on) and the invariant check, and record deviations as fixes in the owning story's files
- [X] T126 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/session-packs packages/lib/sessionPacks`, and `VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/session-packs`; confirm ≥ 80% coverage of new code and that no file under `packages/features/session-packs`, `packages/lib/sessionPacks` or `packages/app-store` imports in a direction forbidden by `agents/rules/architecture-circular-dependencies.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup — blocks every story. T004 → T005 → T006 → T007 are sequential (same file, then the migration); T008–T013 are parallel; T014 needs T006–T007
- **US1 (Phase 3)**: after Foundational — no other story needed
- **US2 (Phase 4)**: after US1 (needs packs, purchases, coverage, the public router)
- **US3 (Phase 5)**: after US2 (needs usages and the booking integration); **must be released with US2**
- **US4 (Phase 6)**: after US1; its booking checks in quickstart need US2
- **US5 (Phase 7)**: after US2 (panel, proof service, eligibility)
- **US6 (Phase 8)**: after US1; T098 needs T089 (US5) for link replacement — if US6 is built first, move T089's `rotateManageLink` into it
- **US7 (Phase 9)**: after US2 and US3
- **US8 (Phase 10)**: after US2; T117 needs the cron route from T078 (US3)
- **Polish (Phase 11)**: T119–T121 after T023 and T028; the rest after the stories they cover

### Story completion order

```text
Setup → Foundational → US1 ─┬─► US2 ─► US3 ─┬─► US7
                            │      │        └─► US8
                            │      └─► US5 ─► US6 (link replacement)
                            └─► US4
```

### Within Each User Story

- Tests are written with (or before) the code they cover and must pass before the slice's PR is marked ready
- Repositories → services (+ DI module / container) → tRPC handlers → hooks → views → pages → strings
- Type-check (`yarn type-check:ci --force`) before running tests; `TZ=UTC` for all test runs

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T008–T013 once the schema tasks are in
- US1: T015–T019 (tests); T020, T021, T023, T024, T025, T026, T029 (different files); T033, T036 after the routers
- US2: T041–T044 (tests); T045, T046, T052, T053, T058, T059
- US3: T066–T069 (tests); T075, T076
- US4 and US5 can proceed in parallel with each other once US2 is merged; US6's UI (T100, T101) in parallel with its service work
- Polish: T119–T123

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit tests in packages/features/session-packs/services/PackCheckoutService.test.ts and PackPurchaseActivationService.test.ts"
Task: "Integration test packages/features/session-packs/services/PackPurchaseActivationService.integration-test.ts"
Task: "Unit tests in packages/features/session-packs/services/PackLinkTokenService.test.ts"

# Independent implementation files together:
Task: "Implement PrismaSessionPackRepository in packages/features/session-packs/repositories/PrismaSessionPackRepository.ts"
Task: "Implement PrismaSessionPackPurchaseRepository in packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts"
Task: "Add pack-checkout types to packages/types/PaymentService.d.ts"
Task: "Implement PackLinkTokenService in packages/features/session-packs/services/PackLinkTokenService.ts"
Task: "Add the Pack purchased email in packages/emails/"
```

## Parallel Example: User Story 2

```bash
Task: "Implement PrismaSessionPackEmailChallengeRepository in packages/features/session-packs/repositories/PrismaSessionPackEmailChallengeRepository.ts"
Task: "Implement PrismaSessionPackUsageRepository use-path methods in packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts"
Task: "Add sessionPack to packages/features/bookings/lib/bookingCreateBodySchema.ts and sessionPackProof to CreateBookingMeta"
Task: "Add sessionPack to packages/types/Calendar.d.ts and packages/features/webhooks/lib/sendPayload.ts"
Task: "Add hasSessionPacks to packages/features/eventtypes/lib/getPublicEvent.ts"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 + Phase 2 (schema PR reviewed first — it proceeds without the "ask first" confirmation, R19)
2. Phase 3 (US1): packs can be defined and sold; validate with quickstart scenario 1
3. Phases 4 and 5 (US2 + US3) together: the first point at which the flag may be turned on for design partners — sessions can be spent **and** returned
4. **STOP and VALIDATE**: quickstart scenarios 1–3 and 9, integration suites for SC-004 / SC-005

US1 alone is the smallest demonstrable increment; US1 + US2 + US3 is the smallest releasable one.

### Incremental Delivery

Then, each independently testable behind the flag: US4 (practice-wide) → US5 (Manage and members) → US6 (holders) → US7 (recurring and seats) → US8 (emails) → Polish (other providers, E2E). Beta target 2027-02-22, GA 2027-04-12 (spec "Other defaults").

### Parallel Team Strategy

After US2 merges: one developer on US3 (required for release), one on US4, one on US5; US6 follows US5, US7 follows US3, US8 can start once the cron route (T078) exists.

---

## Decisions made while generating tasks

Nobody was available to confirm these; each follows the design documents where they speak and takes the safer option where they do not.

| # | Decision | Reason |
|---|----------|--------|
| D1 | Test tasks are included although the spec does not request TDD | plan.md's test plan and gate G7 make them a release condition |
| D2 | Instance-wide event type search and the approve / withdraw procedures are in US4, not US1 (plan slice 2 lists "search" with the service) | They are US4's acceptance scenarios. The rule that someone else's event type starts `PENDING` stays in US1 (T022), so US1 can never cover another host's event type without approval |
| D3 | `PackMaintenanceService`, the cron route and its workflow are created in US3 (plan slice 14 lists them with emails); US8 only adds the expiring-notice step | The return sweep (R6) is part of US3's guarantee and of the US2 + US3 release rule; lapsing unpaid checkouts rides along |
| D4 | The one-time code is sent with the existing `attendee-verify-email.ts` template | The contracts list exactly three new emails and none for the code; if its copy does not fit, a wording change belongs to T047 |
| D5 | Seat return (`cancelAttendeeSeat`) and seat carry-over are in US7, not US3 | No seat can hold a session before US7; the sweep covers any gap |
| D6 | PayPal, HitPay and BTCPay checkout and the Playwright suite are in Polish | They belong to no single story (plan slice 14) |
| D7 | `holders.replaceManageLink` (US6) reuses the rotation built in US5 | One implementation of FR-049; noted as a cross-story dependency |

## Decisions made during implementation

Nobody was available to confirm these; each takes the safer or smaller option.

| # | Decision | Reason |
|---|----------|--------|
| I1 | Extra ledger action `PAYMENT_MISMATCH` and extra error codes (`SessionPackInvalid`, `SessionPackSlugConflict`, `SessionPackDeleteRefused`, `SessionPackPurchaseLimitReached`, `SessionPackPaymentUnavailable`, `SessionPackMemberLimitReached`, `SessionPackMemberEmailTaken`, `SessionPackAdjustmentRefused`, `SessionPackTooManyCodeRequests`) beyond data-model.md | A paid checkout with the wrong amount or currency must leave a trace for the owner; distinct codes let the HTTP layer answer 400 / 404 / 409 / 429 without parsing messages |
| I2 | Three adapters not named in plan.md: `SessionPackPaymentGateway`, `SessionPackTaskScheduler`, `SessionPackMailer` (`packages/features/session-packs/lib/`) | Keeps services free of app-store, tasker and email imports and makes them testable with plain fakes |
| I3 | `CalendarEvent.sessionPack` is `{ purchaseUid, title }` (contracts say title only on the event, uid only on the webhook) | Webhook payloads are built by spreading the event in several places; one shape avoids a mismatch. The uid grants no access; balance and links never travel on the event |
| I4 | Events rebuilt from a stored booking (`CalendarEventBuilder.fromBooking`, `BookingRepository` select) also carry `sessionPack` | Otherwise confirmation-time emails, tasker emails and the `BOOKING_REQUESTED` webhook would lose the pack marker (FR-060) |
| I5 | Reschedule carry-over and session returns are not gated on the `session-packs` flag; using a new session is | Switching the feature off must not strand or lose sessions already held (quickstart scenario 9) |
| I6 | `SessionPackUsage.updatedAt` added (not in data-model.md) and the sweep ignores usages and bookings touched in the last 10 minutes | Found by repeated database runs: a seat or booking being moved looks, for a moment, exactly like a missed return, and the sweep returned its session |
| I7 | `errorConversionMiddleware` (`packages/trpc/server/middlewares/`) now also converts an `ErrorWithCode` that tRPC hands back as a failed result | On this tRPC version resolver errors do not propagate through `next()`, so service errors reached clients as 500. Affects every tRPC procedure: an `ErrorWithCode` now maps to its own code |
| I8 | The proof token for cookieless embeds needed per-call headers: `apps/web/app/_trpc/trpc-client.ts` forwards `op.context.headers` on unbatched calls, and `create-booking.ts` / `create-recurring-booking.ts` accept an optional `{ sessionPackProofToken }` | No existing way to send `x-cal-pack-proof` with one query or one booking request |
| I9 | T125 is left unchecked. Done: type check, Biome, all unit suites, all database integration suites (run repeatedly against a local PostgreSQL built from the migrations, including a new service-level lifecycle test), and a static read-through of every scenario. Not done: the manual browser scenarios | `next dev` exits in this environment on a Next.js security-advisory notice before serving, and no browser is available. The Playwright suites (T124) cover US1, US2, US3, US5 and are written but not executed, as the task specifies |
| I10 | HitPay status and cancel endpoints (T120) are written from the public API reference and verified only against mocked responses | No sandbox credentials; verify against a HitPay sandbox before enabling packs with HitPay |
| I11 | A recurring request must name the same pack on every occurrence or on none; a mixed request is refused before anything is booked, and the route's own creation source overrides the occurrence's | A partly pack-paid series has no defined price; the body must not be able to claim it came from the web app |
| I12 | PRs are not split here; the work is left uncommitted in one working tree as instructed | plan.md's delivery slices remain the intended split for review |

## Notes

- [P] = different files, no dependency on an incomplete task
- Keep each PR to one delivery slice (plan.md), draft, conventional-commit title, < 500 lines and < 10 code files; split a phase further if it exceeds that
- `*.generated.ts` files are never edited by hand; no new dependencies are added
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
