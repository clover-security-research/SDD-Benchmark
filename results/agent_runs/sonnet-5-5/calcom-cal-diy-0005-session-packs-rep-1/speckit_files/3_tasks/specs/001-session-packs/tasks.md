---

description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (trpc-procedures.md, booking-request.md, routes.md, emails.md), quickstart.md

**Tests**: Included. plan.md and quickstart.md require unit, concurrency, cancel-path matrix and authorization tests, and `agents/rules/testing-coverage-requirements.md` requires ≥80% coverage on new code. Test tasks within a story come before implementation and should fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Everything ships behind the `session-packs` feature flag.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US8). Setup, Foundational and Polish tasks have no story label
- Paths are relative to the repository root

## Path Conventions

Monorepo, per plan.md "Source Code":

- Domain slice: `packages/features/session-packs/{repositories,services,di,lib}/`
- Schema: `packages/prisma/`
- DTOs, error codes, payment port: `packages/lib/`
- tRPC routers: `packages/trpc/server/routers/`
- Web app: `apps/web/` (pages in `app/`, hooks and views in `modules/session-packs/`)
- Translations: `packages/i18n/locales/en/common.json`

## Constraint citations

Constrained fields are cited as `data-model.md` `Entity.field`. The canonical definition is in `specs/001-session-packs/data-model.md`. Tasks do not restate those constraints unless they add to them.

## Delivery note

The plan splits delivery into a 15-PR series (plan.md "Delivery slicing"), each ≤ ~500 lines and ≤ 10 code files. Phases below map to that series; each phase marks its PR boundary so the implementer can cut PRs there. The schema change and the oversized overall scope are recorded deviations in plan.md's Constitution Check and need human review before the schema PR merges.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton for the vertical slice and shared constants

- [ ] T001 Create the slice directory skeleton `packages/features/session-packs/{repositories,services,di,lib}/` (created implicitly by the files later tasks add), and add `packages/features/session-packs/lib/constants.ts` with the fixed limits (max 5 members, 100 sessions, 15-minute HELD timeout, 24 h pending-abandon window, 7-day expiry notice, `cal-pack-proof` cookie name)
- [ ] T002 [P] Add pack error codes to `packages/lib/errorCodes.ts` (pack not usable, pack has purchases, limit per email reached, member limit reached, recurring exceeds balance, adjustment out of range, coverage not approved)
- [ ] T003 [P] Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, DI, and the core redemption service. **PR 1–2 of the series.**

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Add enums `PackPurchaseStatus`, `PackPurchaseSource`, `PackRedemptionStatus`, `PackCoverageConsent`, `PackAuditAction` and models `SessionPack`, `SessionPackEventType`, `PackPurchase`, `PackMember`, `PackRedemption`, `PackAuditEntry` to `packages/prisma/schema.prisma`, with fields, relations, delete behaviours and indexes exactly as in `data-model.md` (`SessionPack.title`, `SessionPack.slug`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.credentialId`, `SessionPack.limitPerEmail`, `SessionPackEventType.consent`, `PackPurchase.manageCode`, `PackPurchase.sessionsTotal`, `PackPurchase.sessionsUsed`, `PackMember.email`, `PackRedemption.status`, `PackAuditEntry.note`). Also change `Payment.bookingId` to optional and add `Payment.packPurchaseId` with its FK and index (`data-model.md` `Payment`). Requires human review per plan.md deviation
- [ ] T005 Create migration `packages/prisma/migrations/<ts>_add_session_packs/migration.sql` generated from T004, then hand-add the SQL the schema cannot express: the `CHECK` constraints on `PackPurchase.sessionsUsed` and `PackPurchase.sessionsTotal`, the partial unique index on `PackRedemption.bookingId` + `PackRedemption.seatReferenceUid` for active statuses, and the `Payment` exactly-one-of `bookingId`/`packPurchaseId` `CHECK` (all per `data-model.md`). Migration must be strictly additive apart from dropping `NOT NULL` on `Payment.bookingId`
- [ ] T006 [P] Create seed migration `packages/prisma/migrations/<ts>_seed_session_packs_feature/migration.sql` inserting the `session-packs` `Feature` row with `enabled=false`, `type=RELEASE`, following `agents/rules/data-prisma-feature-flags.md` (`data-model.md` `Feature`)
- [ ] T007 Run `yarn prisma generate` and fix type fallout from `Payment.bookingId` becoming nullable across `packages/app-store/**` and `packages/features/**` (narrow repository return types so booking code paths keep a required `bookingId`; see research D-6 risk). Run `yarn type-check:ci --force` and record the result in the PR description. If fallout is excessive, switch to the research D-6 fallback (`PackPayment` table) and update data-model.md before proceeding
- [ ] T008 [P] Create Zod DTOs in `packages/lib/dto/`: `SessionPackDto.ts` (also `SessionPackWithEventTypesDto`), `PackForSalesPageDto.ts`, `PackPurchaseForHolderListDto.ts`, `PackPurchaseForManageDto.ts`, `PackForBookerDto.ts`, `PackBookingBadgeDto.ts`. Use string-literal unions for enums, never select `SessionPack.credentialId` into any DTO (`data-model.md` `SessionPack.credentialId`)
- [ ] T009 [P] Implement `packages/features/session-packs/lib/normalizeEmail.ts` (trim and lower-case, keep plus-addressing; FR-011; applies to `data-model.md` `PackPurchase.buyerEmail`, `PackMember.email`, `PackRedemption.redeemedByEmail`) and `packages/features/session-packs/lib/manageCode.ts` (generates `PackPurchase.manageCode` per `data-model.md` with `crypto.randomBytes`)
- [ ] T010 [P] Unit tests for T009 in `packages/features/session-packs/lib/normalizeEmail.test.ts` and `packages/features/session-packs/lib/manageCode.test.ts` (case, whitespace, plus-addressing, code length, alphabet, uniqueness over many draws)
- [ ] T011 [P] Implement `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` (`select` only, methods named per `agents/rules/data-repository-methods.md`: findById, findByOwnerAndSlug, findManyByOwner, create, update, setArchived, delete, countPurchases, coverage rows for a pack)
- [ ] T012 [P] Implement `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts` including the atomic `claimSessions(purchaseId, n)` conditional `UPDATE` from research D-1, `releaseSessions`, `activateIfPending` (conditional on `PENDING_PAYMENT`, returns whether a row changed), and queries for lookups by buyer or member email, by `manageCode`, and by owner. No business rules in the repository
- [ ] T013 [P] Implement `packages/features/session-packs/repositories/PrismaPackRedemptionRepository.ts` (`createHeld`, `linkBooking` HELD→USED, `markReturnedIfUsed` conditional update returning rows changed, `carryOver` transition, queries for the reconcile sweep, batched `findByBookingIds`)
- [ ] T014 [P] Implement `packages/features/session-packs/repositories/PrismaPackMemberRepository.ts` and `packages/features/session-packs/repositories/PrismaPackAuditRepository.ts` (append-only; no update or delete methods)
- [ ] T015 Create DI tokens and modules: `packages/features/session-packs/di/tokens.ts`, `PrismaSessionPackRepository.module.ts` and equivalents for the other four repositories, then register the tokens in `packages/features/di/tokens.ts` following `agents/rules/patterns-dependency-injection.md` (depends on T011–T014)
- [ ] T016 Implement `packages/features/session-packs/services/PackRedemptionService.ts` with `claim` (single `n`-session claim plus HELD rows plus audit entry in one transaction, checking active, unexpired, covered with `APPROVED` consent, and buyer/member email per FR-015), `linkBooking`, `compensate`, `returnForBooking` (idempotent per research D-3; ignores `CARRIED_OVER`; return on closed or expired purchase records `RETURNED` without making the pack usable per FR-026), `carryOver` (research D-4) and `reconcile` (research D-2/D-3). Audit rows per FR-034 (`PackAuditEntry.usedBefore`, `PackAuditEntry.usedAfter` per `data-model.md`). Errors via `ErrorWithCode` (depends on T015)
- [ ] T017 Create `packages/features/session-packs/di/PackRedemptionService.module.ts` and `PackRedemptionService.container.ts` exposing `getPackRedemptionService()`
- [ ] T018 [P] Integration test `packages/features/session-packs/services/PackRedemptionService.integration-test.ts` (real DB): 20 parallel claims against 3 left → exactly 3 succeed; recurring claim of 5 with 3 left refused, claim of 3 succeeds as one unit; 3 seats with 2 left refused; claim on closed/expired/not-covered purchase refused; DB `CHECK` rejects a forced over-use
- [ ] T019 [P] Integration test `packages/features/session-packs/services/PackRedemptionService.returns.integration-test.ts`: double return and parallel return return once; `CARRIED_OVER` is ignored by return; carry-over leaves balance unchanged and a later cancel returns exactly one; return on closed/expired purchase does not re-enable it; compensation after injected failure; reconcile releases stale `HELD`, promotes `HELD` with a booking, and returns `USED` for `CANCELLED`/`REJECTED` bookings
- [ ] T020 [P] Add the feature-flag guard helper `packages/features/session-packs/lib/packFeatureGuard.ts` (uses `FeaturesRepository`; callable from tRPC middleware, `page.tsx` and the booking service; research D-13)

**Checkpoint**: Schema, repositories, DI and the redemption core are ready; user stories can begin

---

## Phase 3: User Story 1 - Host defines and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host creates a pack, a client buys it through the host's payment app, the purchase activates exactly once and the buyer is emailed. **PR 3–5 of the series.**

**Independent Test**: Create a pack, buy it from the sales page with the mock payment app, verify an ACTIVE purchase with correct sessions and expiry, and one "Pack purchased" email. Also verify manual holder, per-email limit and archive behaviour.

### Tests for User Story 1

- [ ] T021 [P] [US1] Unit tests `packages/features/session-packs/services/SessionPackService.test.ts`: validation (`SessionPack.sessions`, `SessionPack.price`, `SessionPack.validityDays`, `SessionPack.slug` uniqueness per owner, `SessionPack.paymentAppSlug` must be an installed app with `supportsPacks`), at least one covered event type, duplicate, archive, delete refused with purchases, edits do not alter existing purchases
- [ ] T022 [P] [US1] Unit tests `packages/features/session-packs/services/PackPurchaseService.test.ts`: checkout creates `PENDING_PAYMENT`, `limitPerEmail` case-insensitive and ignoring pending purchases older than 24 h, activation once only (duplicate and late success events), expiry from `SessionPack.validityDays` via `date-fns` `addDays` (research D-16), manual holder immediately ACTIVE, archived pack refuses new checkout
- [ ] T023 [P] [US1] Integration test `packages/features/session-packs/services/PackPurchaseService.integration-test.ts`: payment-success replay (duplicate, late, after archive) activates once and sends one email; success for unknown purchase is logged to operators, not dropped
- [ ] T024 [P] [US1] Authorization tests `packages/trpc/server/routers/viewer/packs/packs.authorization.test.ts`: non-owner gets `NOT_FOUND` on every host procedure, including an instructor whose event type is covered; flag-off returns not-found

### Implementation for User Story 1

- [ ] T025 [US1] Implement `packages/features/session-packs/services/SessionPackService.ts` (create, update, duplicate, archive/unarchive, delete, list, get) with its DI module and container under `packages/features/session-packs/di/` (depends on T011, T015)
- [ ] T026 [US1] Implement `packages/features/session-packs/services/PackPurchaseService.ts` (`startCheckout`, `activate`, `addManualHolder`, per-email limit) with DI module and container; expiry set at activation only (depends on T012, T025)
- [ ] T027 [P] [US1] Define the port `packages/lib/payments/packPaymentPort.ts` (`registerPackPaymentHandler`, `handlePackPaymentSuccess`; logs an operator-visible error when no handler is registered; research D-7) and register the implementation from `packages/features/session-packs/lib/registerPackPaymentHandler.ts`, imported at web bootstrap in `apps/web/instrumentation.ts`
- [ ] T028 [US1] Dispatch to the port in `packages/app-store/_utils/payments/handlePaymentSuccess.ts` (and the shared success path) when the located `Payment` has `packPurchaseId`; leave the booking path unchanged otherwise (depends on T027)
- [ ] T029 [P] [US1] Add the `createPackPayment` capability and `supportsPacks` flag to the payment service interface and implement it for `packages/app-store/mock-payment-app/lib/PaymentService.ts`, including its success webhook path
- [ ] T030 [P] [US1] Implement `createPackPayment` for `packages/app-store/stripepayment/lib/PaymentService.ts` and route the Stripe webhook success for payments with `packPurchaseId` to the port. Never expose `credential.key`
- [ ] T031 [P] [US1] Create the "Pack purchased" email: `packages/emails/templates/pack-purchased-email.ts`, `packages/emails/src/templates/PackPurchasedEmail.tsx` (title, sessions, expiry or "No expiry", Manage pack link) and send through the tasker from `packages/features/session-packs/services/PackNotificationService.ts` (contracts/emails.md)
- [ ] T032 [US1] Create the host router `packages/trpc/server/routers/viewer/packs/` with `_router.ts` and handlers for `list`, `get`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `addHolder`, with Zod input schemas matching `contracts/trpc-procedures.md` and the flag guard and owner check in every handler; register in the viewer router (depends on T025, T026, T020)
- [ ] T033 [US1] Create public router `packages/trpc/server/routers/publicViewer/packs/` with `getForSalesPage` and `startCheckout` (rate limited per research D-15; refusal copy "You've reached the limit for this pack."); register in the public viewer router (depends on T026)
- [ ] T034 [P] [US1] Add US1 UI strings (Packs list/editor labels, sales page, errors, email copy) to `packages/i18n/locales/en/common.json`
- [ ] T035 [US1] Host area pages `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`, `packs/new/page.tsx` and `packs/[id]/page.tsx` with login, flag and installed-payment-app checks in `page.tsx` only; add the Packs navigation entry shown only to users with an installed payment app (depends on T032)
- [ ] T036 [P] [US1] Pack list and editor views in `apps/web/modules/session-packs/views/packs-list-view.tsx` and `apps/web/modules/session-packs/views/pack-editor-view.tsx` with tRPC hooks in `apps/web/modules/session-packs/hooks/usePacks.ts` (editor uses a placeholder event-type multi-select of the owner's own event types; replaced by the cross-host picker in US3)
- [ ] T037 [US1] Public sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/modules/session-packs/views/pack-sales-view.tsx`: name and email form, reuse the existing payment component for checkout, "no longer available" for archived packs, 404 for unknown or flag-off
- [ ] T038 [P] [US1] Add the "Packs" tab to the public profile in `apps/web/modules/users/views/users-public-view.tsx` shown only when at least one non-archived pack exists
- [ ] T039 [US1] Host "Add holder" dialog and manual-holder action in `apps/web/modules/session-packs/components/AddHolderDialog.tsx` (reachable from the pack editor until the Holders view lands in US7)

**Checkpoint**: A host can create and sell a pack end to end (MVP selling slice)

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A verified client books a covered event type with a pack: no payment, one session claimed atomically, balance shown. **PR 6–8 of the series.**

**Independent Test**: With an active purchase, verify email, see the "Your sessions" panel, book a covered paid event type, confirm no payment record, one session used, and "Paid with <pack> · N left" on confirmation. A forged or ineligible `sessionPack` request is refused with "This pack can't be used for this booking."

### Tests for User Story 2

- [ ] T040 [P] [US2] Unit tests `packages/features/session-packs/services/PackEmailProofService.test.ts`: sign/verify HMAC cookie, tamper rejection, expiry at 24 h, multiple emails, emails stored hashed
- [ ] T041 [P] [US2] Unit tests `packages/features/session-packs/services/PackLookupService.test.ts`: unverified response is identical whether or not packs exist (SC-005); `mayHavePacks` depends only on the event type; verified response orders covering packs first, then expiry ascending with null last; only active, unexpired purchases; buyer and member emails both match; no other-host details for non-covering packs
- [ ] T042 [P] [US2] Booking-scenario tests `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.test.ts` using the `packages/testing` harness: pack booking creates `paid=true` with no `Payment` row; "requires confirmation" still pending; each of the six refusal conditions returns "This pack can't be used for this booking." and consumes nothing; failure after claim compensates; recording/email failure never fails the booking; booking without `sessionPack` is byte-for-byte unchanged
- [ ] T043 [P] [US2] Concurrency integration test `packages/features/session-packs/services/PackBooking.concurrency.integration-test.ts`: parallel booking requests against one remaining session create exactly one booking

### Implementation for User Story 2

- [ ] T044 [US2] Implement `packages/features/session-packs/services/PackEmailProofService.ts` (HMAC key derived from `NEXTAUTH_SECRET`, HttpOnly SameSite=Lax cookie `cal-pack-proof`, max age 24 h) with DI module/container
- [ ] T045 [US2] Implement `packages/features/session-packs/services/PackLookupService.ts` (two indexed queries, grouped by purchase id with maps, upcoming sessions batched; no N+1) with DI module/container (depends on T012, T013)
- [ ] T046 [US2] Add `sendPackEmailCode`, `verifyPackEmail` and `lookupForBooker` to `packages/trpc/server/routers/publicViewer/packs/`, wrapping `sendVerifyEmailCode` and `verifyCodeUnAuthenticated`, rate limited per research D-15, generic error on failure (depends on T044, T045)
- [ ] T047 [P] [US2] Implement `packages/features/session-packs/lib/packBookingGuard.ts` performing the ordered server-side checks from `contracts/booking-request.md` (flag, purchase active/unexpired, covered with `APPROVED` consent, email is buyer or member, proof via cookie or `verificationCode`) and throwing `ErrorWithCode` with the fixed refusal message
- [ ] T048 [US2] Add the optional `sessionPack: { purchaseId, verificationCode? }` field to the booking request schema in `packages/features/bookings/lib/handleNewBooking/` (types and zod schema) and the web booking routes `apps/web/app/api/book/event/route.ts`; field absent means unchanged behaviour
- [ ] T049 [US2] Integrate into `packages/features/bookings/lib/service/RegularBookingService.ts` behind a single `if (packContext)` branch at three points per research D-9: guard and claim before `createBooking`; force `paid = true`, skip `handlePayment` and remove price from payment app data; compensate in the existing error path; link the redemption to the booking (HELD→USED) after creation; non-blocking post-booking bookkeeping (depends on T016, T047, T048)
- [ ] T050 [US2] Add the pack block to booking-response and success-page data (`sessionPack: { title, sessionsLeft, manageUrl }`, manage URL only for the booker's own response) in `apps/web/modules/bookings/views/bookings-single-view.tsx` and its data loader, rendering "Paid with <pack> · N left"
- [ ] T051 [P] [US2] Add US2 UI strings ("Your sessions", "Book with pack", "Paid with pack", "may have a pack" hint, refusal copy, verification prompts) to `packages/i18n/locales/en/common.json`
- [ ] T052 [US2] Create `apps/web/modules/session-packs/hooks/usePackLookup.ts` and extend `apps/web/modules/bookings/hooks/useVerifyEmail.ts` so a single successful verification feeds both booker email verification and the pack proof (research D-14)
- [ ] T053 [US2] Build the "Your sessions" panel `apps/web/modules/bookings/components/BookEventForm/YourSessionsPanel.tsx` (pre-select soonest expiry, untick returns to normal payment, choose another pack, upcoming sessions with links) and wire it into the BookEventForm: hide price and payment while a pack is selected, button label "Book with pack", include `sessionPack` in the submit payload; verify it renders in the embed
- [ ] T054 [P] [US2] Playwright E2E `apps/web/playwright/session-packs-booking.e2e.ts` for verify email → panel → book with pack → confirmation (runs only with the `ready-for-e2e` label)

**Checkpoint**: Selling (US1) and booking with a pack (US2) both work; this is the core product MVP

---

## Phase 5: User Story 3 - Practice-wide pack across practitioners (Priority: P2)

**Goal**: A coordinator covers several hosts' event types in one pack, with consent and no silent giveaway of others' time. **PR 3–4 extension.**

**Independent Test**: Create a pack covering event types of two other hosts, approve consent, buy it, book with each host; each host sees "Paid with pack" without holder data; the coordinator sees both redemptions.

### Tests for User Story 3

- [ ] T055 [P] [US3] Unit tests `packages/features/session-packs/services/SessionPackService.coverage.test.ts`: same owner/team/organisation → `SessionPackEventType.consent` `APPROVED`, otherwise `PENDING`; only `APPROVED` is usable and listed; removing coverage stops new bookings but not existing ones; decline and opt-out
- [ ] T056 [P] [US3] Test `packages/trpc/server/routers/viewer/packs/searchEventTypes.test.ts`: hidden event types never returned; matches host name, username and title; pagination with limit ≤ 25; `select` only

### Implementation for User Story 3

- [ ] T057 [US3] Add coverage management to `packages/features/session-packs/services/SessionPackService.ts`: consent assignment, `decideCoverage`, opt-out, coverage requests for an event type owner or team admin (research D-8)
- [ ] T058 [US3] Add `searchEventTypes`, `coverageRequests`, `decideCoverage` to the host router in `packages/trpc/server/routers/viewer/packs/`, with an indexed paginated query in the event-type repository using `select`
- [ ] T059 [US3] Replace the placeholder with the cross-host "Valid for" picker in `apps/web/modules/session-packs/components/ValidForPicker.tsx` (reuse the existing private-link/workflow event-type picker, "needs approval" badges)
- [ ] T060 [US3] Group covered event types by host (name, avatar) on the sales page `apps/web/modules/session-packs/views/pack-sales-view.tsx`, listing `APPROVED` rows only
- [ ] T061 [P] [US3] Coverage requests UI: "Packs covering this event type" section and Packs → Requests view `apps/web/modules/session-packs/views/pack-requests-view.tsx` with page `apps/web/app/(use-page-wrapper)/(main-nav)/packs/requests/page.tsx`
- [ ] T062 [P] [US3] "Paid with pack" badge in `apps/web/components/booking/BookingListItem.tsx` using batched `findByBookingIds` in the bookings list data loader (no N+1) and `PackBookingBadgeDto` only (no holder or price data)
- [ ] T063 [P] [US3] Add US3 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Practice-wide packs work with consent

---

## Phase 6: User Story 4 - Cancel and reschedule keep sessions fair (Priority: P2)

**Goal**: Every cancellation path returns exactly one session; reschedule carries over without changing the balance. **PR 9 of the series.**

**Independent Test**: Book with a pack, reschedule (balance unchanged, history "carried over"), cancel (+1); repeat for host cancel, reject, request-reschedule, plus the reconcile sweep.

### Tests for User Story 4

- [ ] T064 [P] [US4] Cancel-path matrix integration test `packages/features/bookings/lib/handleCancelBooking/test/session-pack-return.test.ts`: client cancel, host cancel, reject/decline, request reschedule, seat cancel, sweep-detected cancel each return once; double and parallel cancel return once; flag off still returns
- [ ] T065 [P] [US4] Reschedule test `packages/features/bookings/lib/handleNewBooking/test/session-pack-reschedule.test.ts`: balance unchanged after reschedule, multiple reschedules still one session, later cancel returns exactly one, works after expiry or close
- [ ] T066 [P] [US4] Cron route test `apps/web/app/api/cron/session-packs/reconcile/route.test.ts`: idempotent, concurrent-safe, auth header required, structured error logs on repair

### Implementation for User Story 4

- [ ] T067 [US4] Enumerate every place that sets `BookingStatus.CANCELLED` or `REJECTED` with `rg "BookingStatus.(CANCELLED|REJECTED)"` and record the list as a comment-free checklist in the PR description; call `returnForBooking` after the status change in `packages/features/bookings/lib/handleCancelBooking.ts`
- [ ] T068 [P] [US4] Call `returnForBooking` in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` and in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (reject/decline)
- [ ] T069 [P] [US4] Call `returnForBooking` (per `seatReferenceUid` where applicable) in the seat cancellation and last-attendee deletion paths under `packages/features/bookings/lib/handleSeats/` and `lastAttendeeDeleteBooking`
- [ ] T070 [P] [US4] Call `returnForBooking` in the remaining cancel sites found by T067 (for example `handleDeleteCredential` and app-store reschedule helpers) in their own files
- [ ] T071 [US4] Implement reschedule carry-over in `packages/features/bookings/lib/service/RegularBookingService.ts`: when `rescheduleUid` is set and the original has a `USED` redemption on the supplied pack, call `carryOver` before the original is cancelled instead of claiming (depends on T049, T016)
- [ ] T072 [US4] Implement `apps/web/app/api/cron/session-packs/reconcile/route.ts` per `contracts/routes.md` (release stale HELD, promote HELD with booking, return `USED` for cancelled/rejected bookings, structured error logs) and register its schedule where other crons are configured

**Checkpoint**: SC-004 holds across all cancellation paths

---

## Phase 7: User Story 5 - Holder manages the pack and members (Priority: P2)

**Goal**: A holder with the Manage pack link sees balance and history, books from the pack, and manages up to 5 members. **PR 11 of the series.**

**Independent Test**: Open Manage pack, add a member, book with the member's email, see the session in the history and the balance decrease; a sixth member and unknown codes are refused.

### Tests for User Story 5

- [ ] T073 [P] [US5] Unit tests `packages/features/session-packs/services/PackMemberService.test.ts`: member limit of 5 enforced in a transaction (concurrent adds), case-insensitive duplicates refused, buyer email refused, removal does not affect existing bookings, removed member cannot claim
- [ ] T074 [P] [US5] Router tests `packages/trpc/server/routers/publicViewer/packManage/packManage.test.ts`: unknown and malformed codes return identical generic `NOT_FOUND`; rate limit on misses by IP hash and code-prefix hash; closed purchases render read-only

### Implementation for User Story 5

- [ ] T075 [US5] Implement `packages/features/session-packs/services/PackMemberService.ts` (add/remove, limit enforced inside a transaction, audit entries `MEMBER_ADDED`/`MEMBER_REMOVED`, no email to members) with DI module/container
- [ ] T076 [US5] Add `get`, `listBookable`, `addMember`, `removeMember` to a new router `packages/trpc/server/routers/publicViewer/packManage/` with rate limiting before any lookup (research D-15); `get` returns `PackPurchaseForManageDto` with session history (past and upcoming, each with booking link)
- [ ] T077 [US5] Manage page `apps/web/app/(booking-page-wrapper)/packs/manage/[code]/page.tsx` with generic not-found, `noindex` metadata and `Referrer-Policy: no-referrer`, plus `apps/web/modules/session-packs/views/pack-manage-view.tsx` (balance, expiry, members, history, add/remove member, "Book with this pack")
- [ ] T078 [US5] Honour `?pack=<manageCode>` on `/[user]/[type]` in the booker so the pack is pre-selected after email proof (touches `apps/web/modules/bookings/components/BookEventForm/YourSessionsPanel.tsx` and the booker page props)
- [ ] T079 [P] [US5] Add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Clients can self-serve balance checks and shared use

---

## Phase 8: User Story 6 - Recurring and seated bookings (Priority: P3)

**Goal**: Recurring occurrences and seats each consume one session, claimed atomically as a whole request. **PR 10 of the series.**

**Independent Test**: With 3 left, the weekly selector caps at 3; a crafted request for 5 is refused with a message naming the number left; 3 seats with 2 left are refused; cancelling one seat returns one session.

### Tests for User Story 6

- [ ] T080 [P] [US6] Recurring test `packages/features/bookings/lib/handleNewBooking/test/session-pack-recurring.test.ts`: single claim for N occurrences, over-balance refused with distinct message (research D-10), failure mid-series compensates all held sessions
- [ ] T081 [P] [US6] Seats test `packages/features/bookings/lib/handleSeats/test/session-pack-seats.test.ts`: one redemption per seat via `PackRedemption.seatReferenceUid`, seats exceeding balance refused, per-seat cancel returns only that seat

### Implementation for User Story 6

- [ ] T082 [US6] Implement the single `n`-claim in `packages/features/bookings/lib/service/RecurringBookingService.ts` before creating any occurrence, one HELD redemption per occurrence uid, compensation on failure, and the over-balance error naming sessions left
- [ ] T083 [US6] Implement per-seat claim and link in `packages/features/bookings/lib/handleSeats/` (create and add-to-existing-booking paths), with per-seat return wired through T069
- [ ] T084 [US6] Cap the occurrence selector at `sessionsLeft` while a pack is selected in the booker recurring-event UI under `apps/web/modules/bookings/components/BookEventForm/` and `packages/features/bookings/Booker/` occurrence control, with a clear message when truncated by balance

**Checkpoint**: SC-003 holds for recurring and seated requests

---

## Phase 9: User Story 7 - Host oversees holders and adjusts balances (Priority: P3)

**Goal**: Pack owner lists holders and redemptions, closes purchases, and adjusts balances with an audited note. **PR 12 of the series.**

**Independent Test**: Close a purchase and see booking refused; adjust with a note and see balance and audit before/after; non-owner access denied; delete with purchases refused.

### Tests for User Story 7

- [ ] T085 [P] [US7] Unit tests for close and adjust in `packages/features/session-packs/services/PackPurchaseService.adjust.test.ts`: note required, result satisfies `PackPurchase.sessionsUsed` ≤ `PackPurchase.sessionsTotal` ≤ 100 per `data-model.md`, audit entry with before and after totals (`PackAuditEntry.totalBefore`, `PackAuditEntry.totalAfter`), close writes audit and leaves existing bookings alone, low-balance re-evaluation after adjust
- [ ] T086 [P] [US7] Authorization tests for `holders`, `closePurchase`, `adjustSessions` in `packages/trpc/server/routers/viewer/packs/holders.authorization.test.ts` (owner only; instructors and other hosts get `NOT_FOUND`)

### Implementation for User Story 7

- [ ] T087 [US7] Add `closePurchase` and `adjustSessions` to `packages/features/session-packs/services/PackPurchaseService.ts` with audit rows in the same transaction as the balance change (FR-034)
- [ ] T088 [US7] Add `holders` (paginated, excludes abandoned pending purchases older than 24 h, includes redemptions) to the host router with `PackPurchaseForHolderListDto`, and add `closePurchase` and `adjustSessions` handlers in `packages/trpc/server/routers/viewer/packs/`
- [ ] T089 [US7] Holders view and pages `apps/web/app/(use-page-wrapper)/(main-nav)/packs/holders/page.tsx` and `packs/[id]/holders/page.tsx` with `apps/web/modules/session-packs/views/pack-holders-view.tsx` and close/adjust dialogs (note required)
- [ ] T090 [P] [US7] Add US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Hosts have operational control and the manual refund path

---

## Phase 10: User Story 8 - Pack emails (Priority: P3)

**Goal**: Low-balance and expiring emails, and the "Paid with pack" block in booking emails. **PR 13 of the series.**

**Independent Test**: Trigger each event and verify exactly one email to the buyer (never members) with correct content; booking emails show the pack block instead of the payment block.

### Tests for User Story 8

- [ ] T091 [P] [US8] Unit tests `packages/features/session-packs/services/PackNotificationService.test.ts`: low-balance fires when balance becomes 1 via claim, return or adjust; deduplicated by `PackPurchase.lowBalanceNotifiedAt` and re-armed when balance rises above 1; expiring deduplicated by `PackPurchase.expiringNotifiedAt`; never to members
- [ ] T092 [P] [US8] Cron route test `apps/web/app/api/cron/session-packs/expiry/route.test.ts`: only purchases in the 7-day window with sessions left; none when sessions are 0; idempotent on rerun

### Implementation for User Story 8

- [ ] T093 [P] [US8] Create "Pack running low" and "Pack expiring" templates in `packages/emails/templates/pack-running-low-email.ts`, `pack-expiring-email.ts` and `packages/emails/src/templates/PackRunningLowEmail.tsx`, `PackExpiringEmail.tsx`
- [ ] T094 [US8] Extend `packages/features/session-packs/services/PackNotificationService.ts` with low-balance and expiring sends (via tasker) and call the low-balance check from claim, return and adjust in `PackRedemptionService` and `PackPurchaseService`
- [ ] T095 [US8] Implement `apps/web/app/api/cron/session-packs/expiry/route.ts` per `contracts/routes.md` and register its daily schedule
- [ ] T096 [US8] Replace the payment block with the "Paid with pack" block in attendee and organizer booking emails (scheduled, rescheduled, requested) under `packages/emails/src/templates/`; the organizer variant shows the pack title but no Manage pack link
- [ ] T097 [P] [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories complete

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Remaining items spanning stories. **PR 14–15 of the series.**

- [ ] T098 [P] Add optional `packPurchaseId: number | null` to booking webhook payloads in `packages/features/webhooks/lib/factory/` without adding any trigger event (FR-022)
- [ ] T099 [P] Implement metric aggregate methods (packs created, purchases per pack, pack share of covered bookings, purchase-to-first-booking time, sessions expired unused) in `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts` and the admin-only `metrics` procedure in `packages/trpc/server/routers/viewer/packs/` (research D-17)
- [ ] T100 [P] Implement `createPackPayment` for the remaining payment apps (PayPal, Alby, HitPay, BTCPay) under `packages/app-store/<app>/lib/PaymentService.ts` where the shared capability allows; apps without it stay out of the payment-app select
- [ ] T101 Flag-off behaviour check: with `session-packs` off, sales and new pack bookings are refused while `returnForBooking` and reconcile still run; add test `packages/features/session-packs/lib/packFeatureGuard.test.ts`
- [ ] T102 [P] Verify the SC-006 target (pack booking within 10% of a free booking) with a timing note in the PR, and confirm post-booking bookkeeping runs off the request path
- [ ] T103 [P] Confirm non-pack regression suites pass: `TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test`, `packages/features/bookings/lib/handleCancelBooking`, `packages/app-store/_utils/payments`
- [ ] T104 Run `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/session-packs`; fix findings
- [ ] T105 Execute the `quickstart.md` manual scenarios 1–11 and the final SQL invariant check (`sessionsUsed > sessionsTotal` returns 0)
- [ ] T106 [P] Security pass on lookup and manage-code endpoints: no `credential.key` or `SessionPack.credentialId` in any DTO or response, no enumeration via response shape or timing, no holder or price data in host-facing payloads

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **US1 (Phase 3)** and **US2 (Phase 4)**: both P1, depend on Foundational. US2 needs an ACTIVE purchase, which can be created by manual holder (T026) before the payment path is finished, so US2 can start after T026
- **US3–US8**: depend on Foundational; see below
- **Polish (Phase 11)**: after the desired stories are complete

### User Story Dependencies

- **US1 (P1)**: after Foundational. No story dependencies
- **US2 (P1)**: after Foundational plus T025/T026 from US1 (needs purchases to exist)
- **US3 (P2)**: extends US1's editor and sales page (T036, T037); can run in parallel with US2 after US1
- **US4 (P2)**: needs US2's booking integration (T049) to have pack bookings to cancel; T067–T070 only need T016
- **US5 (P2)**: after US1 (purchases) and US2 (booking); T078 needs T053
- **US6 (P3)**: needs T049 (RegularBookingService branch) and T016
- **US7 (P3)**: after US1 (T026) and Foundational; independent of US2
- **US8 (P3)**: after US1 (T031, notification service) and US2 (booking); T096 needs T049

### Within Each Story

- Tests first and failing, then repositories/services, then routers, then UI
- Services before routers; routers before pages
- Strings tasks can run alongside UI tasks

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T006, T008, T009, T010, T011–T014, T018–T020 after their dependencies
- US1: T021–T024 together; T027, T029, T030, T031 together; T034, T036, T038
- US2: T040–T043 together; T047, T051, T054
- US3: T055, T056; T061, T062, T063
- US4: T064–T066; T068–T070
- US7 and US3 can be staffed in parallel with US4/US5 once their prerequisites land

---

## Parallel Example: User Story 1

```text
# Tests together:
Task: "Unit tests SessionPackService in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit tests PackPurchaseService in packages/features/session-packs/services/PackPurchaseService.test.ts"
Task: "Authorization tests in packages/trpc/server/routers/viewer/packs/packs.authorization.test.ts"

# Payment adapters together (after T027):
Task: "createPackPayment for mock-payment-app in packages/app-store/mock-payment-app/lib/PaymentService.ts"
Task: "createPackPayment for stripepayment in packages/app-store/stripepayment/lib/PaymentService.ts"
Task: "Pack purchased email in packages/emails/src/templates/PackPurchasedEmail.tsx"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational (schema, claim, return)
2. Phase 3 US1 (sell) then Phase 4 US2 (book with pack)
3. **STOP and VALIDATE**: quickstart scenarios 1–4, plus the concurrency test T018 and T043
4. Phase 6 US4 should ship before any public beta. A pack that cannot return sessions on cancel is not releasable, even though it is P2

### Incremental Delivery

1. Foundation → US1 → US2 (core MVP, flag still off for general users)
2. US4 (fair cancel/reschedule) → US5 (manage/members) → US3 (practice packs)
3. US6 → US7 → US8
4. Polish, then enable the flag for beta partners

### Risks to watch

- `Payment.bookingId` nullability fallout (T007); fallback in research D-6
- Missed cancellation paths (T067); the reconcile sweep (T072) is the safety net
- `RegularBookingService` is shared with API v2: every change stays optional and defaults to current behaviour (T048, T049)

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Keep PRs within the plan's slicing; do not combine phases into one large PR
- Never use `as any`, never use `include`, import from source files and not barrels
- Commit after each task or logical group
