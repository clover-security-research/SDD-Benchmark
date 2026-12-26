# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included. The spec sets measurable security, concurrency and reconciliation criteria (SC-004 to SC-007), plan.md has a Testing Strategy, and the repository requires at least 80% coverage of new code.

**Organization**: Tasks are grouped by user story, so that each story can be built and tested on its own once its dependencies are met.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)
- Rules for a field are cited as `data-model.md` followed by `Entity.field`. The definition there is canonical and is not repeated here.

## Conventions for every task

- Read the cited contract or research section first. Follow `CLAUDE.md` and `agents/rules/`.
- Prisma only in repositories, `select` and never `include`, `ErrorWithCode` outside tRPC, DTOs from `packages/lib/dto/`, no `as any`, no imports from barrel files.
- Each new repository or service gets a `*.module.ts` with a `moduleLoader`, and each service used from outside the slice a `*.container.ts`, in `packages/features/session-packs/di/`. This is part of the task that creates the class.
- Every history entry is written in the same transaction as the change it records.
- UI and email text uses `t()`. Add the keys to `packages/i18n/locales/en/common.json` in the same task. That file is shared, so parallel tasks must merge their additions.
- Logs contain ids and a reason code only: no emails, tokens, codes or links.
- Unit tests are `*.test.ts` and Postgres tests are `*.integration-test.ts`, next to the code. Write a story's tests first and see them fail.

## Decisions made while creating the tasks

Nobody was available to answer questions. These points were decided here and should be checked in review.

1. **Email confirmation is foundational.** plan.md has it in PR 7, but US1 scenario 7 needs it: a pack with a per-email limit confirms the address before checkout (research R11). It is therefore in Phase 2.
2. **One more column on `PackPurchase`: `checkoutData Json?`.** The provider contract returns `data` and passes it back to `getSettlement` (Alby's `verify` URL and invoice), but data-model.md has nowhere to store it. T006 adds it. It is server-only and never logged or returned, except for the invoice text shown on the checkout page.
3. **One more booking-ending path.** `BookingAttendeesRemoveService` deletes an `Attendee`, which cascades to its `BookingSeat`. Research R6 does not list it. T108 covers it.
4. **A basic Manage pack page is in US2**, because US2 scenario 5 starts from it. US5 adds sessions, members and link replacement.
5. **A read-only Holders list is in US1**, because the US1 independent test checks it. US6 adds the detail page and actions.
6. **API v2 needs wiring.** It builds its own `RegularBookingService`, so new dependencies must be provided there too (T080). This adds no pack support to API v2.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Names, errors and headers that all later work uses

- [X] T001 Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts` and its default `false` in `apps/web/modules/feature-flags/hooks/useFlags.ts`, and fix any other exhaustive `AppFlags` object that the type check reports
- [X] T002 Create `packages/features/session-packs/di/tokens.ts` with `SESSION_PACKS_DI_TOKENS`, and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T003 [P] Add `PackCannotBeUsed` to `packages/lib/errorCodes.ts`, map it to HTTP 400 in `packages/lib/server/getServerErrorFromUnknown.ts`, and add its translation "This pack can't be used for this booking." to `packages/i18n/locales/en/common.json`
- [X] T004 [P] Add `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` for `/booking/packs/:path*` in `apps/web/next.config.ts` (research R9)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared utilities, history, rate limits, and proof of email

**⚠️ CRITICAL**: No user story can start until this phase is complete. A maintainer must approve the schema before T009 is merged (plan.md, Open Points). Work can continue on the branch meanwhile.

### Schema

- [X] T005 Add models `SessionPack` and `PackCoverage` and the coverage status enum to `packages/prisma/schema.prisma`, following `data-model.md`: `SessionPack.uid`, `SessionPack.ownerId`, `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentAppSlug`, `SessionPack.credentialId`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.archivedAt`, `PackCoverage.packId`, `PackCoverage.eventTypeId`, `PackCoverage.status`, `PackCoverage.approvedByUserId`, `PackCoverage.decidedAt`, `PackCoverage.lastRequestedAt`. Add only relation fields to `User`, `EventType` and `Credential`
- [X] T006 Add models `PackPurchase`, `PackMember` and `PackAccessLink` and the purchase enums to `packages/prisma/schema.prisma`, following `data-model.md`: `PackPurchase.uid`, `PackPurchase.packId`, `PackPurchase.holderName`, `PackPurchase.holderEmail`, `PackPurchase.status`, `PackPurchase.source`, `PackPurchase.title`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.sessionsTotal`, `PackPurchase.sessionsUsed`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.paymentAppSlug`, `PackPurchase.credentialId`, `PackPurchase.externalPaymentId`, `PackPurchase.checkoutTokenHash`, `PackPurchase.checkoutExpiresAt`, `PackPurchase.nextSettlementCheckAt`, `PackPurchase.settlementAttempts`, `PackPurchase.paymentProblem`, `PackPurchase.purchasedEmailSentAt`, `PackPurchase.lowBalanceEmailSentAt`, `PackPurchase.expiringEmailSentAt`, `PackMember.purchaseId`, `PackMember.name`, `PackMember.email`, `PackMember.addedAt`, `PackMember.removedAt`, `PackAccessLink.publicId`, `PackAccessLink.purchaseId`, `PackAccessLink.memberId`, `PackAccessLink.version`, `PackAccessLink.revokedAt`. Task-specific addition: `checkoutData Json?` on `PackPurchase` (decision 2)
- [X] T007 Add models `PackRedemption`, `PackSessionAdjustment` and `PackHistoryEntry` and their enums to `packages/prisma/schema.prisma`, following `data-model.md`: `PackRedemption.purchaseId`, `PackRedemption.email`, `PackRedemption.status`, `PackRedemption.bookingId`, `PackRedemption.bookingUid`, `PackRedemption.eventTypeId`, `PackRedemption.sessionStartsAt`, `PackRedemption.seatReferenceUid`, `PackRedemption.holdExpiresAt`, `PackRedemption.holdGroupId`, `PackRedemption.settledAt`, `PackRedemption.returnedAt`, `PackSessionAdjustment.purchaseId`, `PackSessionAdjustment.delta`, `PackSessionAdjustment.note`, `PackSessionAdjustment.userId`, `PackHistoryEntry.action`, `PackHistoryEntry.actorType`, `PackHistoryEntry.actorUserId`, `PackHistoryEntry.actorEmail`, `PackHistoryEntry.packId`, `PackHistoryEntry.purchaseId`, `PackHistoryEntry.redemptionId`, `PackHistoryEntry.eventTypeId`, `PackHistoryEntry.bookingUid`, `PackHistoryEntry.usedBefore`, `PackHistoryEntry.usedAfter`, `PackHistoryEntry.totalBefore`, `PackHistoryEntry.totalAfter`, `PackHistoryEntry.note`. Add only a relation field to `Booking`
- [X] T008 Add models `PackDeviceProof`, `PackEmailChallenge` and `PackRateLimit` to `packages/prisma/schema.prisma`, following `data-model.md`: `PackDeviceProof.deviceTokenHash`, `PackDeviceProof.email`, `PackDeviceProof.purchaseId`, `PackDeviceProof.accessLinkId`, `PackDeviceProof.expiresAt`, `PackDeviceProof.lastUsedAt`, `PackEmailChallenge.publicId`, `PackEmailChallenge.email`, `PackEmailChallenge.codeHash`, `PackEmailChallenge.deviceTokenHash`, `PackEmailChallenge.attempts`, `PackEmailChallenge.expiresAt`, `PackEmailChallenge.consumedAt`, `PackRateLimit.key`, `PackRateLimit.windowStart`, `PackRateLimit.count`
- [X] T009 Create the migration with `yarn prisma migrate dev --create-only --name add_session_packs` in `packages/prisma/migrations/`, and add by hand every check constraint and partial unique index marked **SQL** in `data-model.md`. Then run it and `yarn prisma generate` (depends on T005, T006, T007, T008)
- [X] T010 Create the migration `seed_session_packs_feature` in `packages/prisma/migrations/`, inserting the disabled `session-packs` row in `Feature` as shown in `agents/rules/data-prisma-feature-flags.md`
- [X] T011 Test in `packages/features/session-packs/repositories/constraints.integration-test.ts` that Postgres rejects every violation of the hand-written checks and partial indexes, and that deleting a pack owner's user still works and keeps history entries

### Shared utilities

- [X] T012 [P] Create `packages/features/session-packs/lib/normalizeEmail.ts` (trim and lowercase only, never `extractBaseEmail`) with tests, including `a+x@` differing from `a@` (FR-021)
- [X] T013 [P] Create `packages/features/session-packs/lib/packTokens.ts` with tests: random tokens, hashing, HMAC of codes, and the calculated private link token of research R4, with a purpose-specific key derived from `CALENDSO_ENCRYPTION_KEY`, constant-time comparison, and an error when the key is missing
- [X] T014 [P] Create Zod schemas in `packages/features/session-packs/lib/validation.ts` with tests at each boundary, enforcing `data-model.md`: `SessionPack.title`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, `PackSessionAdjustment.delta`, `PackSessionAdjustment.note`. Task-specific addition: buyer, holder and member names are 1–100 characters without URLs or control characters (research R8)
- [X] T015 [P] Create `packages/features/session-packs/lib/assertSameOrigin.ts` with tests: `Origin` must equal the web app's origin, and a missing or different one is refused (research R3)
- [X] T016 [P] Create `packages/features/session-packs/lib/assertPacksEnabled.ts` with tests, using `checkIfFeatureIsEnabledGlobally` and throwing `NOT_FOUND` when the switch is off
- [X] T017 [P] Create `packages/features/session-packs/types.ts` with `PackActor`, `PackFunding`, `BookingTarget` and the other types in `contracts/booking-integration.md`
- [X] T018 [P] Create `packages/features/session-packs/repositories/PrismaPackHistoryRepository.ts`, append-only, accepting a transaction, with the values in `data-model.md` `PackHistoryEntry.action` and `PackHistoryEntry.actorType`

### Rate limits

- [X] T019 [P] Create `packages/features/session-packs/repositories/PrismaPackRateLimitRepository.ts` with one atomic upsert per window on `data-model.md` `PackRateLimit.key`, `PackRateLimit.windowStart` and `PackRateLimit.count`
- [X] T020 Create `packages/features/session-packs/services/PackRateLimitService.ts` with the limits in the table of `contracts/trpc-api.md`, hashed keys, and refusal when the check itself fails. Add unit tests and a parallel test in `packages/features/session-packs/services/PackRateLimitService.integration-test.ts`

### Proof of email

- [X] T021 [P] Write `packages/features/session-packs/services/PackAccessService.integration-test.ts`: a code works once, expires, stops after 5 attempts and works only on the requesting device; two parallel confirmations of one code give one success; signed-in proof requires a verified address; a link proof is limited to one purchase and person; use extends expiry at most once a day; forgetting removes proofs
- [X] T022 [P] Create `packages/features/session-packs/repositories/PrismaPackEmailChallengeRepository.ts` and `packages/features/session-packs/repositories/PrismaPackDeviceProofRepository.ts`, with conditional updates for `data-model.md` `PackEmailChallenge.attempts` and `PackEmailChallenge.consumedAt`, and for `PackDeviceProof.expiresAt` and `PackDeviceProof.lastUsedAt`
- [X] T023 [P] Create `packages/features/session-packs/repositories/PrismaPackAccessLinkRepository.ts` (create, find by `publicId`, raise `version`, revoke) for `data-model.md` `PackAccessLink.version` and `PackAccessLink.revokedAt`
- [X] T024 Create `packages/features/session-packs/services/PackAccessService.ts`: request and confirm codes, prove by session, open a link, find the proof for an email and optional purchase, forget an email, and create, replace and revoke links (which also deletes their proofs). Requesting a code does no pack lookup (research R3, R4) (depends on T020, T022, T023)
- [X] T025 [P] Create `packages/features/session-packs/lib/deviceCookie.ts` with tests: `HttpOnly`, `SameSite=None; Secure` on HTTPS and `Lax` in development, and `Partitioned` when set from an embed
- [X] T026 Send the code with the existing template through `packages/emails/auth-email-service.ts`, called from `packages/features/session-packs/services/PackNotificationService.ts` (new). The email contains the code and no text entered by the requester

### API skeleton and confirmation UI

- [X] T027 Create `packages/trpc/server/routers/viewer/packs/_router.tsx` with a feature-gated procedure and `access`, register it in `packages/trpc/server/routers/viewer/_router.tsx`, add `apps/web/pages/api/trpc/packs/[trpc].ts`, and add `"packs"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`. `showPacks` follows FR-049
- [X] T028 Create `packages/trpc/server/routers/publicViewer/packs/_router.tsx` with feature gate, origin check and rate limits, and `requestCode`, `confirmCode` and `forgetEmail`. Register it in `packages/trpc/server/routers/publicViewer/_router.tsx`. Every call with an email or token is a mutation (depends on T024, T025, T026)
- [X] T029 Test in `packages/trpc/server/routers/publicViewer/packs/packs.test.ts` that `requestCode` gives the same status, body and headers for a holder's address and an unknown one, that a wrong `Origin` is refused, and that limits return `TOO_MANY_REQUESTS`
- [X] T030 Create `apps/web/modules/session-packs/components/ConfirmEmailForm.tsx` and `apps/web/modules/session-packs/hooks/useConfirmEmail.ts`: request a code, enter it, resend, with errors announced to screen readers

**Checkpoint**: The schema is in place, an email address can be confirmed on a device, and all pack endpoints refuse requests while the switch is off.

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host defines a pack for their own event types and sells it on a public page. The buyer pays and gets an email.

**Independent Test**: Create a pack covering the host's own event type, buy it with a test payment, and check that the purchase is active with the right sessions and expiry, that the email arrives, and that it appears under Holders. (The link in the email opens once US2 is built.)

### Tests for User Story 1 ⚠️

- [X] T031 [P] [US1] Write `packages/features/session-packs/services/SessionPackService.integration-test.ts`: every limit is enforced on create and update, hidden, team and other users' event types are refused, another owner's pack gives `NOT_FOUND`, delete is refused with any purchase and while a checkout starts, and duplicate copies no approvals
- [X] T032 [P] [US1] Write `packages/features/session-packs/services/PackCheckoutService.integration-test.ts`: terms are copied from the stored pack, the per-email limit holds with parallel checkouts and different capitalisation, abandoned checkouts stop counting, a limited pack requires a confirmed email, and a failed provider call frees the limit
- [X] T033 [P] [US1] Write `packages/features/session-packs/services/PackSettlementService.integration-test.ts`: 10 parallel settlements give one activation, one expiry and one email; wrong amount, currency or reference and a closed purchase set `paymentProblem`; pending and network errors do not activate; a late payment activates; settlement works with the switch off
- [X] T034 [P] [US1] Write `apps/web/playwright/session-packs/sell-pack.e2e.ts` with the mock payment app: create, buy, "check your email", Holders list, archive, and quickstart scenarios 1, 2 and 22

### Pack definitions

- [X] T035 [P] [US1] Create `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` with ownership in every owner query, and a method that locks the pack row
- [X] T036 [P] [US1] Create `packages/features/session-packs/repositories/PrismaPackCoverageRepository.ts`, with the "effective" rule on `data-model.md` `PackCoverage.status` and `PackCoverage.approvedByUserId` in one shared condition used by every caller
- [X] T037 [P] [US1] Create `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts`: create, find, conditional activation, and settlement scheduling, for `data-model.md` `PackPurchase.status`, `PackPurchase.nextSettlementCheckAt` and `PackPurchase.settlementAttempts`
- [X] T038 [P] [US1] Create `packages/lib/dto/SessionPackDto.ts` and `packages/lib/dto/PackPurchaseDto.ts` with Zod schemas for the return values in `contracts/trpc-api.md`
- [X] T039 [US1] Create `packages/features/session-packs/services/PackCoverageService.ts`: add and remove the owner's own event types as approved, `isCovered`, and effective coverage grouped by host. Refuse colleagues' event types until T121
- [X] T040 [US1] Create `packages/features/session-packs/services/SessionPackService.ts`: list, get, create, update, duplicate, archive, unarchive, delete and "on sale", validating with T014 and checking `data-model.md` `SessionPack.credentialId`, `SessionPack.currency` and `SessionPack.paymentAppSlug` against the owner's installed apps (depends on T035, T039)
- [X] T041 [US1] Add `list`, `get`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `paymentApps` and `purchases` to `packages/trpc/server/routers/viewer/packs/_router.tsx`, with one handler and schema file each in the same folder

### Checkout and settlement

- [X] T042 [US1] Create the interface in `packages/app-store/_utils/packs/PackCheckoutProvider.ts` and the map in `packages/app-store/_utils/packs/packCheckoutProviders.ts`, as in `contracts/checkout-provider.md`. The purchase `uid` is the `reference`. The mock app is in the map only in E2E runs
- [X] T043 [P] [US1] Implement `packages/app-store/mock-payment-app/lib/PackCheckoutProvider.ts` with a local test page at `apps/web/app/(booking-page-wrapper)/booking/packs/checkout/mock/page.tsx` that returns 404 outside E2E runs
- [X] T044 [P] [US1] Implement `packages/app-store/stripepayment/lib/PackCheckoutProvider.ts` with a hosted Checkout Session on the connected account, and tests from recorded responses for paid, pending, failed, wrong amount, wrong currency and network error
- [X] T045 [P] [US1] Implement `packages/app-store/paypal/lib/PackCheckoutProvider.ts` (read the order, capture only if approved and not captured) with the same set of tests, plus a repeated `getSettlement`
- [X] T046 [P] [US1] Implement `packages/app-store/hitpay/lib/PackCheckoutProvider.ts` with the same set of tests
- [X] T047 [P] [US1] Implement `packages/app-store/btcpayserver/lib/PackCheckoutProvider.ts`, accepting `Settled` and not `Processing`, with the same set of tests
- [X] T048 [P] [US1] Implement `packages/app-store/alby/lib/PackCheckoutProvider.ts`, storing the `verify` URL and invoice in `checkoutData`, checking the preimage, and refusing addresses without `verify`, with the same set of tests. The `verify` URL comes from a third party, so fetch it only after the checks in `packages/lib/ssrfProtection.ts`
- [X] T049 [US1] Create `packages/features/session-packs/services/PackCheckoutService.ts` following "Starting a checkout" in `contracts/checkout-provider.md`: lock and commit first, call the provider afterwards. Limited packs return `EMAIL_CONFIRMATION_REQUIRED` until the address is confirmed (research R11) (depends on T042, T037, T024)
- [X] T050 [US1] Create `packages/features/session-packs/services/PackSettlementService.ts` following "Settlement" in `contracts/checkout-provider.md`, setting `data-model.md` `PackPurchase.activatedAt`, `PackPurchase.expiresAt` and `PackPurchase.paymentProblem` and creating the holder's link. Checks run at increasing intervals for 72 hours and do not depend on the switch (depends on T049)
- [X] T051 [US1] Create the Pack purchased email in `packages/emails/src/templates/PackPurchasedEmail.tsx` and `packages/emails/templates/pack-purchased-email.ts`, escaping all entered text
- [X] T052 [US1] Add a `sendPackEmail` task in `packages/features/tasker/tasks/sendPackEmail.ts`, registered in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`, with ids only in its payload. In `PackNotificationService.ts`, claim `data-model.md` `PackPurchase.purchasedEmailSentAt` with a conditional update, build the link when sending, and make a failed send available for retry (depends on T050, T051)
- [X] T053 [US1] Create `packages/features/session-packs/services/PackMaintenanceService.ts` with isolated, batched steps: settle due checkouts, queue missed Pack purchased emails, and delete expired challenges, proofs and rate-limit rows
- [X] T054 [US1] Add `apps/web/app/api/cron/session-packs/route.ts` authenticated like `apps/web/app/api/cron/webhookTriggers/route.ts`, the every-minute workflow `.github/workflows/cron-sessionPacks.yml`, and an entry in `apps/web/cron-tester.ts`, with a route test for a missing and wrong key
- [X] T055 [US1] Add `startCheckout` and `checkoutStatus` to `packages/trpc/server/routers/publicViewer/packs/_router.tsx`, with handler files in the same folder. No price, currency or session count is accepted, and provider calls are limited to one per 3 seconds per purchase

### Pages

- [X] T056 [US1] Create `apps/web/modules/session-packs/views/pack-form-view.tsx` with a Valid for picker for the owner's own visible event types, and the pages `apps/web/app/(use-page-wrapper)/event-types/packs/new/page.tsx` and `apps/web/app/(use-page-wrapper)/event-types/packs/[id]/page.tsx` with permission checks in `page.tsx` (depends on T041)
- [X] T057 [US1] Create `apps/web/modules/session-packs/views/packs-list-view.tsx` and `apps/web/app/(use-page-wrapper)/event-types/packs/page.tsx` with copy link, duplicate, archive and delete, offering archive when delete is refused
- [X] T058 [US1] Add the Packs item to `apps/web/modules/shell/navigation/Navigation.tsx`, shown when `packs.access.showPacks` is true
- [X] T059 [US1] Create the read-only `apps/web/modules/session-packs/views/pack-holders-view.tsx` and `apps/web/app/(use-page-wrapper)/event-types/packs/[id]/holders/page.tsx`, showing balance, expiry, status and payment problem
- [X] T060 [P] [US1] Create `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/modules/session-packs/views/pack-sales-view.tsx`: event types grouped by host with name and avatar, name and email form, `ConfirmEmailForm` when required, and a clear message when the pack cannot be bought
- [X] T061 [P] [US1] Create `apps/web/app/(booking-page-wrapper)/[user]/packs/embed/page.tsx`, which passes to the existing event type embed page for the slug `packs` (research R9)
- [X] T062 [P] [US1] Create `apps/web/app/(booking-page-wrapper)/booking/packs/checkout/[token]/page.tsx` and `apps/web/modules/session-packs/views/pack-checkout-view.tsx`: poll `checkoutStatus`, show the Lightning invoice as a QR code with the `react-qr-code` package already in `apps/web`, then "check your email". Never show the pack link or the full address (FR-014)
- [X] T063 [US1] Add the Packs tab to `apps/web/modules/users/views/users-public-view.tsx`, and in `apps/web/server/lib/[user]/getServerSideProps.ts` load the packs on sale and skip the single event type redirect when there are any (research F12). Extend `apps/web/modules/users/views/users-public-view.test.tsx`

**Checkpoint**: A pack can be created, bought and seen under Holders. It cannot be spent yet.

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A client with a confirmed email books a covered event type in one step, without paying.

**Independent Test**: With an active purchase, book a paid, covered event type on a device where the email is confirmed. No payment is requested and the balance drops by one.

### Tests for User Story 2 ⚠️

- [X] T064 [P] [US2] Write `packages/features/session-packs/services/PackBookingService.integration-test.ts`: 50 parallel bookings for one session give one success; closed, expired, empty, uncovered, unproven and non-member cases all give the same error; a rolled-back booking leaves the balance unchanged; a change between `resolveFunding` and `applyFunding` is refused
- [X] T065 [P] [US2] Write `packages/features/bookings/lib/handleNewBooking/test/session-packs.integration-test.ts`: no payment and `Booking.paid` stays false; host confirmation, limits, notice and blocklists still apply; one confirmation satisfies the booker verification; a rejected request returns the session; dry runs and decoys reserve nothing; an existing pending booking not held by the same purchase is not reused; two packs in one seated booking are tracked separately; a seated booking of another event type is refused
- [X] T066 [P] [US2] Write `apps/web/pages/api/book/event.session-packs.test.ts`: `packAccess`, `packHoldId`, `paid` and similar fields in the body are ignored, a wrong `Origin` is refused, a known `packPurchaseUid` without proof is refused, and requests without a pack behave as before
- [X] T067 [P] [US2] Extend `packages/trpc/server/routers/publicViewer/packs/packs.test.ts`: `forBooking` gives the same `UNCONFIRMED` answer for known and unknown addresses without a pack lookup, `openLink` refuses revoked and altered tokens, and `manage` gives `NOT_FOUND` for every failure
- [X] T068 [P] [US2] Write `packages/features/session-packs/services/packLeak.integration-test.ts`: collect guest and host emails, calendar events, webhook payloads, task payloads and logs of a pack booking with a guest, and check that none contains a pack link and that only the main attendee's email contains a balance
- [X] T069 [P] [US2] Write `apps/web/modules/session-packs/components/YourSessionsPanel.test.tsx` for each state in the "Booking form" table of `contracts/ui-and-emails.md`, including an answer for an earlier address that arrives late
- [X] T070 [P] [US2] Write `apps/web/playwright/session-packs/book-with-pack.e2e.ts` for quickstart scenarios 5, 6 and 7, booking from the private link, unticking the pack to pay, and the embed

### Reserving sessions

- [X] T071 [US2] Create `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts`: the conditional reservation SQL of research R5, redemption creation, and the conditional `IN_USE` to `RETURNED` change that decrements only for changed rows, for `data-model.md` `PackRedemption.status`, `PackRedemption.settledAt`, `PackRedemption.returnedAt` and `PackPurchase.sessionsUsed`. Take locks in the order booking, redemption, purchase
- [X] T072 [US2] Create `packages/features/session-packs/repositories/PrismaPackMemberRepository.ts` with the current-member lookup on `data-model.md` `PackMember.email` and `PackMember.removedAt`, used by every membership check
- [X] T073 [US2] Create `packages/features/session-packs/services/PackBookingService.ts` with `resolveFunding` and `applyFunding` for `NONE` and `NEW`, as in `contracts/booking-integration.md`. Every failure throws `PackCannotBeUsed` and logs its reason (depends on T071, T072, T039, T024)
- [X] T074 [US2] Create `packages/features/session-packs/services/PackRedemptionService.ts` with `releaseForBookings`, which marks redemptions of started bookings as settled and leaves them used (research R6)

### Booking creation

- [X] T075 [US2] Add `packPurchaseUid` to `packages/features/bookings/lib/bookingCreateBodySchema.ts`, and `packAccess` and `packHoldId` to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`
- [X] T076 [US2] Accept `funding` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and call `applyFunding` in its transaction after `tx.booking.create`, accepting a pre-generated first seat `referenceUid`
- [X] T077 [US2] Make changes 1 to 5 and 7 of "Changes in `RegularBookingService`" (`contracts/booking-integration.md`) in `packages/features/bookings/lib/service/RegularBookingService.ts`, with the new dependency in `packages/features/bookings/di/RegularBookingService.module.ts`, and return `paidWithPack` (depends on T073, T075, T076)
- [X] T078 [US2] Skip only the event type's booker code for an address that is already proven in `packages/features/bookings/lib/handleNewBooking/checkIfBookerEmailIsBlocked.ts` and its call in `RegularBookingService.ts`. Blocklists still apply
- [X] T079 [US2] Pass `funding` through `packages/features/bookings/lib/handleSeats/handleSeats.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, call `applyFunding` in the transaction that adds the seat, and require the seated booking to have the same event type (research F11)
- [X] T080 [US2] Export the pack services from `packages/platform/libraries/bookings.ts` and provide them in `apps/api/v2/src/lib/services/regular-booking.service.ts` and `apps/api/v2/src/lib/modules/regular-booking.module.ts`. API v2 passes no `packAccess`, so it cannot start a pack booking (decision 6)
- [X] T081 [US2] Build `packAccess` from the cookie and session in `apps/web/pages/api/book/event.ts`, checking `Origin` when `packPurchaseUid` is present and never copying `packAccess` or `packHoldId` from the body. In `apps/web/pages/api/book/recurring-event.ts`, refuse a pack until T146
- [X] T082 [US2] Release sessions of rejected requests, single and series, in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`

### Panel and private link

- [X] T083 [US2] Create `packages/features/session-packs/services/PackHolderViewService.ts` and `packages/lib/dto/PackHolderViewDto.ts` with the panel data (usable packs that cover the event type, first-expiring first) and a basic Manage pack view: pack, balance, expiry, status and covered event types
- [X] T084 [US2] Add `isCovered`, `forBooking`, `openLink` and `manage` to `packages/trpc/server/routers/publicViewer/packs/_router.tsx`, with handler files in the same folder. `forBooking` returns `UNCONFIRMED` before any pack lookup (depends on T083)
- [X] T085 [P] [US2] Create `apps/web/app/(booking-page-wrapper)/booking/packs/open/page.tsx`, which posts the token from the fragment once, clears the fragment, and continues to Manage pack
- [X] T086 [US2] Create `apps/web/app/(booking-page-wrapper)/booking/packs/manage/[purchaseUid]/page.tsx` and `apps/web/modules/session-packs/views/manage-pack-view.tsx` with the basic view and "Book with this pack" links that add `?pack=<purchaseUid>`. Without proof, show the same confirmation prompt for any uid
- [X] T087 [US2] Create `apps/web/modules/session-packs/hooks/usePackPanel.ts` and `apps/web/modules/session-packs/components/YourSessionsPanel.tsx`: debounced email, neutral prompt, radio group, preselection with `?pack=` first, and "Forget this email on this device" (depends on T030, T084)
- [X] T088 [US2] Pass the panel as an optional slot from `apps/web/modules/bookings/components/BookerWebWrapper.tsx` through `apps/web/modules/bookings/components/Booker.tsx` to `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`, with the "Book with pack" button and no price or payment. Do not show it for recurring event types yet
- [X] T089 [US2] Hide the price while a pack is selected in `apps/web/modules/bookings/components/EventMeta.tsx` and `apps/web/modules/bookings/components/event-meta/Details.tsx`
- [X] T090 [US2] Send the selection: an optional parameter in `packages/platform/atoms/hooks/bookings/useHandleBookEvent.ts`, passed from `apps/web/modules/bookings/hooks/useBookings.ts` and mapped in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`. Atoms do not use it

### Emails, booking page, list and webhooks

- [X] T091 [US2] Add `PackEmailContext` in `packages/emails/lib/packEmailContext.ts` and `packages/emails/src/components/PaidWithPack.tsx`, and accept it as a separate argument in the request, scheduled and declined functions of `packages/emails/email-manager.ts`. Match the main attendee by exact email, give hosts the title only, and give everyone else nothing. Never put it on `evt` (research R8)
- [X] T092 [US2] Build the context in `PackNotificationService.ts` and pass it from `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/handleConfirmation.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (depends on T091, T077)
- [X] T093 [US2] Rebuild the context from the booking id in `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, so that the async path shows the same block and no task payload contains pack data
- [X] T094 [US2] Show "Paid with ... · N left" in `apps/web/modules/bookings/views/bookings-single-view.tsx`, loaded in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` only for a viewer with proof for the redemption's email. Hosts see the label only
- [X] T095 [US2] Add `paidWithPack` in one query per page to `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, and the "Paid with pack" label to `apps/web/components/booking/BookingListItem.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, with a test for who can see it
- [X] T096 [US2] Add optional `packPurchaseUid` to `packages/features/webhooks/lib/dto/types.ts`, `packages/features/webhooks/lib/sendPayload.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` for created, rescheduled and requested bookings, set after client metadata is spread so that it cannot be overridden

**Checkpoint**: Packs can be bought and spent, including for seats. Cancelling does not yet return a session.

---

## Phase 5: User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

**Goal**: Rescheduling keeps the session. Ending a booking before its start returns the session exactly once, by any route.

**Independent Test**: From a known balance, book, reschedule twice and cancel. The balance drops by one, stays unchanged through both reschedules, and returns to the starting value.

### Tests for User Story 3 ⚠️

- [X] T097 [P] [US3] Write `packages/features/session-packs/services/PackRedemptionService.integration-test.ts`: cancel against cancel, cancel against reschedule and reschedule against reschedule return or move at most one session; a started booking is settled and never returned; closed and expired purchases still carry over and correct their balance
- [X] T098 [P] [US3] Write `packages/features/bookings/lib/handleNewBooking/test/session-packs-reschedule.integration-test.ts` for each step of research R7: chains, a changed email or event type, a cancelled or already rescheduled original, a booking paid with money, and Request reschedule followed by the old link asking for payment (quickstart 9 to 13)
- [X] T099 [P] [US3] Write `packages/features/session-packs/services/bookingEndingPaths.integration-test.ts` with one case before and one after the start time for every row of the research R6 table, plus attendee removal (decision 3)
- [X] T100 [P] [US3] Write `packages/features/bookings/lib/handleSeats/test/session-packs-seats.integration-test.ts` for each seated case in research R7 and quickstart scenario 16
- [X] T101 [P] [US3] Write `apps/web/playwright/session-packs/reschedule-cancel.e2e.ts` for the independent test, as client and as host

### Carry-over

- [X] T102 [US3] Add `CARRY_OVER` to `resolveFunding` and `applyFunding` in `packages/features/session-packs/services/PackBookingService.ts`, in the order of research R7. If the conditional move changes no row, the transaction fails (depends on T073, T074)
- [X] T103 [US3] Move the redemption, or release it when the email or event type changed, in the reschedule transaction of `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, and pass the original booking to `resolveFunding` in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T104 [US3] Show no price and no panel when the reschedule carries a session over, in `apps/web/modules/session-packs/hooks/usePackPanel.ts` and `BookerWebWrapper.tsx`. Decide this on the server from the original booking, without revealing the pack to an unproven viewer

### Returns

- [X] T105 [US3] Add `releaseSeat` and `moveSeat` to `packages/features/session-packs/services/PackRedemptionService.ts` for `data-model.md` `PackRedemption.seatReferenceUid`, including the change to `HELD` for a seat that moves to an empty time
- [X] T106 [US3] Release in `packages/features/bookings/lib/handleCancelBooking.ts`, for one booking, a whole seated booking, and the remaining or subsequent occurrences
- [X] T107 [P] [US3] Release the seat in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` (depends on T105)
- [X] T108 [P] [US3] Release the seat of a removed attendee in `packages/features/bookings/services/BookingAttendeesRemoveService.ts`, reading its `referenceUid` before the attendee is deleted (depends on T105)
- [X] T109 [P] [US3] Handle host moves in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` (move kept seats, release dropped duplicates) and `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` (settle started sessions first, then update the start time) (depends on T105)
- [X] T110 [US3] Handle client seat moves in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`: move to an existing booking, or hold and consume for an empty time and release on failure. Refuse a seat that cannot be carried over unless a valid pack is selected. `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts` must not release (depends on T105, T102)
- [X] T111 [P] [US3] Release in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T112 [P] [US3] Release in `packages/app-store/vital/lib/reschedule.ts`, `packages/app-store/wipemycalother/lib/reschedule.ts`, `packages/app-store/hitpay/api/callback.ts` and `packages/app-store/hitpay/lib/PaymentService.ts` (exception in plan.md, Complexity Tracking)
- [X] T113 [P] [US3] Release in `packages/features/credentials/handleDeleteCredential.ts` before attendees are deleted
- [X] T114 [P] [US3] Release in the supplied transaction at the caller of `cancelBookingForManagedEventReassignment` in `packages/features/bookings/repositories/BookingRepository.ts`, without business logic in the repository method
- [X] T115 [P] [US3] Release upcoming bookings before a host account is deleted, in `packages/features/users/lib/deleteUser.ts`, `packages/trpc/server/routers/viewer/users/_router.ts` and `packages/trpc/server/routers/viewer/me/deleteMeWithoutPassword.handler.ts`
- [X] T116 [US3] Add the safety net of research R6 to `packages/features/session-packs/services/PackMaintenanceService.ts`: release expired holds, and return sessions that a path missed after 10 minutes, with an error log. Test that a move in progress is not touched

### Emails

- [X] T117 [US3] Pass `PackEmailContext` with the balance after the change to the reschedule, seat, cancellation and Request reschedule emails in `packages/emails/email-manager.ts`, and from `handleCancelBooking.ts`, `cancelAttendeeSeat.ts`, `attendeeRescheduleSeatedBooking.ts` and `requestReschedule.handler.ts`

**Checkpoint**: The minimum set for customers is complete. The switch can be turned on for a trial after the Phase 11 checks for these stories pass.

---

## Phase 6: User Story 4 - Coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A pack covers colleagues' event types once each owner has approved.

**Independent Test**: Add another user's event type. It cannot be booked with the pack before approval, can be booked after it, and cannot be newly booked after withdrawal.

### Tests for User Story 4 ⚠️

- [X] T118 [P] [US4] Write `packages/features/session-packs/services/PackCoverageService.integration-test.ts`: each state change, only the current owner decides, a change of owner ends coverage, one new request per 24 hours, search returns no hidden or team event types and no email addresses, and approval at once covers existing purchases
- [X] T119 [P] [US4] Write `apps/web/playwright/session-packs/approve-coverage.e2e.ts` for quickstart scenarios 17 and 18

### Implementation for User Story 4

- [X] T120 [US4] Add search to `packages/features/session-packs/repositories/PrismaPackCoverageRepository.ts` and `packages/features/session-packs/services/PackCoverageService.ts` with the limits and fields of research R10
- [X] T121 [US4] Allow colleagues' visible, user-owned event types in `packages/features/session-packs/services/SessionPackService.ts` and `PackCoverageService.ts`, starting as waiting, and add request, approve, decline and withdraw following the state diagram for `data-model.md` `PackCoverage.status`, `PackCoverage.approvedByUserId`, `PackCoverage.decidedAt` and `PackCoverage.lastRequestedAt`
- [X] T122 [P] [US4] Create the approval request and terms changed emails in `packages/emails/src/templates/PackApprovalRequestEmail.tsx`, `packages/emails/src/templates/PackTermsChangedEmail.tsx` and matching classes in `packages/emails/templates/`. They link to the signed-in approval page and never approve by themselves
- [X] T123 [US4] Send them through `packages/features/session-packs/services/PackNotificationService.ts` and the `sendPackEmail` task: on a request, and when price, currency, sessions or validity changes (FR-006) (depends on T121, T122)
- [X] T124 [US4] Add `searchEventTypes`, `requestApproval`, `coverageRequests` and `decideCoverage` to `packages/trpc/server/routers/viewer/packs/_router.tsx`, with handler files in the same folder, and count open requests in `access`
- [X] T125 [US4] Extend the picker in `apps/web/modules/session-packs/views/pack-form-view.tsx` with instance-wide search, "Waiting for approval" and other states, and asking again
- [X] T126 [US4] Add approval requests and covered event types to `apps/web/modules/session-packs/views/packs-list-view.tsx`, with the information in US4 scenario 3 and approve, decline and withdraw

**Checkpoint**: Practice-wide packs work.

---

## Phase 7: User Story 5 - Holder checks the pack and shares it with family (Priority: P2)

**Goal**: The holder sees the full pack and adds up to five people, who book with their own email.

**Independent Test**: Open a holder link, add a member, book as that member, then remove them. They can no longer book with or view the pack.

### Tests for User Story 5 ⚠️

- [X] T127 [P] [US5] Write `packages/features/session-packs/services/PackMemberService.integration-test.ts`: the limit holds with parallel additions, own address and duplicates are refused ignoring capitalisation, members cannot change membership, removal ends links and proofs and keeps bookings, and no email is sent on adding
- [X] T128 [P] [US5] Write `packages/features/session-packs/services/PackHolderViewService.test.ts`: `bookingUrl` only for the viewer's own bookings, no form answers, and members cannot manage
- [X] T129 [P] [US5] Write `apps/web/playwright/session-packs/share-pack.e2e.ts` for quickstart scenario 19

### Implementation for User Story 5

- [X] T130 [US5] Create `packages/features/session-packs/services/PackMemberService.ts`: add and remove while the purchase row is locked, following `data-model.md` `PackMember.name`, `PackMember.email` and `PackMember.removedAt`. Adding creates the member's link, and removing revokes it with its proofs
- [X] T131 [US5] Extend `packages/features/session-packs/services/PackHolderViewService.ts` and `packages/lib/dto/PackHolderViewDto.ts` with members and all past and upcoming sessions as in FR-040
- [X] T132 [US5] Add holder link replacement to `packages/features/session-packs/services/PackAccessService.ts` with a history entry, and the email in `packages/emails/src/templates/PackLinkReplacedEmail.tsx` and `packages/emails/templates/pack-link-replaced-email.ts`
- [X] T133 [US5] Add `addMember`, `removeMember` and `replaceMyLink` to `packages/trpc/server/routers/publicViewer/packs/_router.tsx`, with handler files in the same folder (depends on T130, T132)
- [X] T134 [US5] Extend `apps/web/modules/session-packs/views/manage-pack-view.tsx` with the session list, members, the notice that everyone on the pack sees its sessions, and "Replace my link". Members see no management controls

**Checkpoint**: Holders can share and check their packs.

---

## Phase 8: User Story 6 - Pack owner manages holders (Priority: P2)

**Goal**: The owner adds a cash client, corrects a balance with a note, and closes a purchase.

**Independent Test**: Add a holder manually, adjust the balance and close the purchase. Check the balance, the history and that new pack bookings are refused.

### Tests for User Story 6 ⚠️

- [X] T135 [P] [US6] Write `packages/features/session-packs/services/PackPurchaseService.integration-test.ts`: a manual purchase is active at once and sends one email, an adjustment needs a note and cannot go below used sessions during parallel bookings, closing stops new bookings and keeps existing ones, and colleagues' bookings contain no uid, link or answers
- [X] T136 [P] [US6] Write `packages/trpc/server/routers/viewer/packs/packs.authorization.test.ts`: for every `viewer.packs` procedure, another user and a covered instructor get `NOT_FOUND`
- [X] T137 [P] [US6] Write `apps/web/playwright/session-packs/manage-holders.e2e.ts` for the independent test

### Implementation for User Story 6

- [X] T138 [US6] Create `packages/features/session-packs/services/PackPurchaseService.ts`: list, detail with the visibility rule of FR-041, `addHolder`, `adjustSessions` and `closePurchase`, following `data-model.md` `PackPurchase.source`, `PackPurchase.sessionsTotal`, `PackPurchase.closedAt`, `PackSessionAdjustment.delta` and `PackSessionAdjustment.note`. Adding sessions clears `data-model.md` `PackPurchase.lowBalanceEmailSentAt`
- [X] T139 [US6] Add `purchase`, `addHolder`, `adjustSessions`, `closePurchase` and `replaceHolderLink` to `packages/trpc/server/routers/viewer/packs/_router.tsx`, with handler files in the same folder. `replaceHolderLink` uses T132 and never returns the link
- [X] T140 [US6] Add "Add holder" to `apps/web/modules/session-packs/views/pack-holders-view.tsx`
- [X] T141 [US6] Create `apps/web/modules/session-packs/views/pack-purchase-view.tsx` and `apps/web/app/(use-page-wrapper)/event-types/packs/[id]/holders/[purchaseUid]/page.tsx` with redemptions, adjustments, history, payment problem, and adjust, close and replace link

**Checkpoint**: Owners can replace their spreadsheet.

---

## Phase 9: User Story 7 - Client books a recurring series with a pack (Priority: P3)

**Goal**: Each occurrence uses one session, and a series is reserved completely or refused.

**Independent Test**: With 5 sessions left, book a series of 5 and see a balance of 0. With 4 left, a submitted series of 5 books nothing.

### Tests for User Story 7 ⚠️

- [X] T142 [P] [US7] Write `packages/features/bookings/lib/service/RecurringBookingService.session-packs.integration-test.ts` for quickstart scenarios 14 and 15, mixed emails, event types or packs, a false `recurringCount`, a crash that leaves holds, and cancelling one or all remaining occurrences
- [X] T143 [P] [US7] Write `apps/web/playwright/session-packs/recurring.e2e.ts` for the independent test

### Implementation for User Story 7

- [X] T144 [US7] Add `holdSeries`, `releaseHolds` and `HELD` funding to `packages/features/session-packs/services/PackBookingService.ts`, using `data-model.md` `PackRedemption.holdExpiresAt` and `PackRedemption.holdGroupId`
- [X] T145 [US7] Reserve before the first booking, pass one `packHoldId` per occurrence and release the rest in `finally`, in `packages/features/bookings/lib/service/RecurringBookingService.ts` and `packages/features/bookings/di/RecurringBookingService.module.ts`. Provide the dependency in `apps/api/v2/src/lib/services/recurring-booking.service.ts` and `apps/api/v2/src/lib/modules/recurring-booking.module.ts` (depends on T144)
- [X] T146 [US7] Build `packAccess` and check `Origin` in `apps/web/pages/api/book/recurring-event.ts`, replacing the refusal from T081
- [X] T147 [US7] Show the panel for recurring event types in `apps/web/modules/bookings/components/BookerWebWrapper.tsx`, and limit the count to the sessions left in `apps/web/modules/bookings/components/event-meta/Occurences.tsx`

**Checkpoint**: Series work with packs.

---

## Phase 10: User Story 8 - Client is kept informed (Priority: P3)

**Goal**: The holder is told once when one session is left, and once seven days before unused sessions expire.

**Independent Test**: Bring one purchase to one session left and another to seven days before expiry. Each triggers one email, to the holder only.

### Tests for User Story 8 ⚠️

- [X] T148 [P] [US8] Write `packages/features/session-packs/services/PackNotificationService.integration-test.ts`: each email is sent once with parallel runs; none for closed, expired, empty or one-session packs as FR-046 says; a series from 3 to 0 sends nothing; adding sessions allows the low-balance email again

### Implementation for User Story 8

- [X] T149 [P] [US8] Create `packages/emails/src/templates/PackRunningLowEmail.tsx` and `packages/emails/src/templates/PackExpiringEmail.tsx`, with matching classes in `packages/emails/templates/`
- [X] T150 [US8] Queue Pack running low after a committed reservation that leaves exactly one session, claimed with `data-model.md` `PackPurchase.lowBalanceEmailSentAt`, in `packages/features/session-packs/services/PackNotificationService.ts` and its caller `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T151 [US8] Queue Pack expiring, claimed with `data-model.md` `PackPurchase.expiringEmailSentAt`, as a step in `packages/features/session-packs/services/PackMaintenanceService.ts`

**Checkpoint**: All stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, whole-feature checks and release preparation. Run T153 to T161 for US1 to US3 before the first trial, and again at the end.

- [X] T152 [P] Create `packages/features/session-packs/repositories/PrismaPackMetricsRepository.ts` and `packages/features/session-packs/services/PackMetricsService.ts` with the five figures of FR-052, tests, and the admin-only `metrics` procedure in `packages/trpc/server/routers/viewer/packs/_router.tsx`
- [X] T153 [P] Test in `packages/features/session-packs/services/featureSwitch.integration-test.ts` that with the switch off every sales, lookup and new booking call is refused, while carry-over, returns and settlement still work (quickstart 21)
- [X] T154 [P] Create `packages/features/session-packs/lib/reconciliation.integration-test.ts`, which runs mixed parallel bookings, moves, cancellations and adjustments and then the balance query of `quickstart.md`, which must return no rows (SC-004, SC-005)
- [X] T155 [P] Test in `packages/emails/src/templates/packEmails.test.tsx` that HTML, links and control characters in titles, names and descriptions appear as plain text in all pack emails (FR-047)
- [X] T156 [P] Check that `packages/platform/atoms/booker/BookerPlatformWrapper.tsx` shows no panel and that API v2 booking responses are unchanged, adding a test where none exists
- [X] T157 Measure `forBooking` with 10,000 purchases against the 2-second goal of SC-008, and fix missing indexes or repeated queries in `packages/features/session-packs/repositories/`
- [X] T158 [P] Describe the cron route, `CRON_API_KEY`, `CALENDSO_ENCRYPTION_KEY` and the alerts listed in plan.md in `packages/features/session-packs/README.md`
- [X] T159 Run the regression suites listed in `quickstart.md`, and `yarn vitest run packages/features/session-packs` in unit and integration mode, and fix any failure
- [X] T160 Run all 22 scenarios in `specs/001-session-packs/quickstart.md` by hand or E2E and record any that could not be run
- [X] T161 Run `yarn type-check:ci --force` and `yarn biome check .` from the repository root (scripts in `package.json`), and fix all new problems

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──> Foundational ──> US1 ──> US2 ──> US3 ──> trial possible
                            │       │       │
                            │       │       └──> US7
                            │       ├──> US4 (search and approval need only US1)
                            │       ├──> US5 ──> US6 (only for replaceHolderLink)
                            │       └──> US8
                            └──> US6 (all other parts)
All wanted stories ──> Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | – |
| US2 | US1 | A purchase and effective coverage must exist. Tests can create both directly in the database |
| US3 | US2 | Moves and returns redemptions made in US2 |
| US4 | US1; US2 to test booking | Extends coverage |
| US5 | US2 | Extends Manage pack and links |
| US6 | US1; US2 to test closed purchases; T132 | Extends the Holders list |
| US7 | US2, US3 | Uses holds, and returns for occurrences |
| US8 | US1, US2 | The low-balance email follows a reservation |

### Within each story

Tests first, then repositories, services, tRPC, pages. Tasks that edit the same file run in ID order even when no dependency is stated. The files edited most often are `packages/prisma/schema.prisma`, the two pack `_router.tsx` files, `RegularBookingService.ts`, `createBooking.ts`, `PackBookingService.ts`, `PackNotificationService.ts` and `common.json`.

### Suggested pull requests

Each group keeps to the size rule in `CLAUDE.md` (500 lines, 10 code files) and leaves the feature off. Split a group further if it grows. PR numbers are those in plan.md; PR 7 moves before PR 3 (decision 1).

| Plan PR | Tasks |
|---|---|
| 1 | T001, T005 to T011 |
| 2 | T002 to T004, T012 to T020 |
| 7 | T021 to T030; the link and Manage pack pages T085 and T086 go with PR 12 |
| 3 | T031, T035 to T041 |
| 4 | T032, T033, T042 to T044, T049, T050, T053, T054, T055 |
| 5 | T045 to T048 |
| 6 | T034, T051, T052, T056 to T063 (owner pages and public pages separately) |
| 8 | T064, T071 to T074, T097, T102, T105 |
| 9 | T065, T066, T075 to T078, T080 to T082 |
| 10 | T098, T099, T103, T106, T111 to T116 |
| 11 | T079, T100, T107 to T110 |
| 12 | T067, T069, T070, T083 to T090, T104, T101 |
| 13 | T068, T091 to T096, T117 |
| 14 | US4: T118 to T126 |
| 15 | US5: T127 to T134 |
| 16 | US6: T135 to T141 |
| 17 | US7: T142 to T147 |
| 18 | US8: T148 to T151, and T152 |
| After 18 | T153 to T161. Run T153 to T161 for US1 to US3 once before the first trial, after PR 13 |

---

## Parallel Examples

```text
Foundational  T012, T013, T014, T015, T016, T017
              then T019, T022, T023, T025
US1           T035, T036, T037, T038
              then, after T042: T043, T044, T045, T046, T047, T048
              then T060, T061, T062
US2           T064 to T070; later T085 beside the booking creation tasks
US3           after T074: T111, T112, T113, T114, T115
              after T105: T107, T108, T109
US4           T118, T119, T122
US5           T127, T128, T129
US6           T135, T136, T137
US7           T142, T143
US8           T148, T149
```

After US2, separate people can work on US3, US4, US5 and most of US6 at the same time.

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1, then check US1's independent test. This is the first increment that can be shown: a pack is sold and recorded.
2. **Do not turn the switch on for customers yet.** Clients could buy sessions that they cannot spend, or lose sessions when they cancel. The minimum release is US1 + US2 + US3, matching the rollout rule in plan.md.

### Incremental delivery

1. US1 to US3 with the Phase 11 checks: first trial with single-host packs.
2. US4: practices with several instructors.
3. US5 and US6: sharing, and owner tools. Both are wanted before the design partner beta, because owners need them to correct mistakes.
4. US7 and US8, then the rest of Phase 11.

### Outside these tasks

- Product must confirm spec decisions 1 to 3 and research R11.
- Each payment adapter needs a check against a sandbox account. Take one that fails out of the provider map.
- Every deployment must call the cron route each minute.
- The migration that turns the switch on for general availability is a release step, made after the beta (research R12).

## Validation record (T159 to T161)

- **Automated**: all unit suites pass except 18 `calendar-subscription` tests in `apps/web/app/api`, which fail on the original commit too. All 292 Postgres tests of packs and bookings pass, and so do all 19 Playwright specs in `apps/web/playwright/session-packs`, run against a development server with the mock payment app and a mail catcher.
- **Quickstart scenarios in a browser**: 1, 2, 5 to 7, 9, 14, 17, 19 and 22.
- **Quickstart scenarios only as Postgres tests**: 3, 4, 8, 10 to 13, 15, 16, 18, 20 and 21.
- **Not run**: payments with the real providers (Stripe, PayPal, HitPay, BTCPay Server, Alby), whose adapters are tested against stubbed responses; the cron workflow on GitHub; the rest of the repository's E2E suite.
- **Build**: `next build` compiles, type checks and generates all pages, then exits with an error because of the security notice for the installed Next.js version.
- **Types and lint**: `apps/web`, `packages/app-store` and `packages/trpc` have no type errors, and the changed files have no new Biome errors. API v2 has one type error that was there before, in `test/mocks/calendars-service-mock.ts`. After a change to a router, build `packages/trpc` before type checking `apps/web`.
